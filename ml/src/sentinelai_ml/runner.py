"""Reproducible, provenance-recorded offline experiment runner.

The runner deliberately requires a human decision and rationale for every
feature flagged by the schema audit. It never silently removes a column.
"""

from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from sklearn.model_selection import GroupShuffleSplit

import joblib
import numpy as np
import pandas as pd

from sentinelai_ml.dataset import DatasetValidationError, calculate_sha256, inspect_csv
from sentinelai_ml.experiments import run_baseline_experiment
from sentinelai_ml.leakage_audit import audit_dataset_leakage
from sentinelai_ml.splitting import create_stratified_split


def load_feature_decisions(
    decisions_path: str | Path, findings: list[dict[str, str]]
) -> tuple[dict[str, dict[str, str]], tuple[str, ...]]:
    """Validate explicit keep/exclude decisions for every schema warning."""
    path = Path(decisions_path).expanduser()
    if not path.exists() or not path.is_file():
        raise DatasetValidationError(f"Feature-decision file does not exist: {path}")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DatasetValidationError(
            f"Could not read feature-decision JSON: {exc}"
        ) from exc

    if not isinstance(raw, dict):
        raise DatasetValidationError("Feature decisions must be a JSON object keyed by column name.")

    flagged = {finding["column"] for finding in findings}
    supplied = set(raw)
    missing = sorted(flagged - supplied)
    unexpected = sorted(supplied - flagged)
    if missing or unexpected:
        details = []
        if missing:
            details.append("missing decisions for: " + ", ".join(missing))
        if unexpected:
            details.append("decisions supplied for unflagged/unknown columns: " + ", ".join(unexpected))
        raise DatasetValidationError("Feature-decision coverage is invalid (" + "; ".join(details) + ").")

    decisions: dict[str, dict[str, str]] = {}
    excluded: list[str] = []
    for column in sorted(flagged):
        entry = raw[column]
        if not isinstance(entry, dict):
            raise DatasetValidationError(f"Decision for '{column}' must be an object.")
        decision = entry.get("decision")
        reason = entry.get("reason")
        if decision not in {"keep", "exclude"}:
            raise DatasetValidationError(
                f"Decision for '{column}' must be either 'keep' or 'exclude'."
            )
        if not isinstance(reason, str) or not reason.strip():
            raise DatasetValidationError(
                f"A non-empty research rationale is required for '{column}'."
            )
        decisions[column] = {"decision": decision, "reason": reason.strip()}
        if decision == "exclude":
            excluded.append(column)

    return decisions, tuple(excluded)


def _validate_provenance(provenance: dict[str, str]) -> dict[str, str]:
    required = ("dataset_name", "dataset_version", "source_url", "licence", "download_date")
    missing = [key for key in required if not str(provenance.get(key, "")).strip()]
    if missing:
        raise DatasetValidationError(
            "Dataset provenance is incomplete; provide: " + ", ".join(missing)
        )
    if not provenance["source_url"].startswith(("https://", "http://")):
        raise DatasetValidationError("source_url must be an http or https URL.")
    try:
        date.fromisoformat(provenance["download_date"])
    except ValueError as exc:
        raise DatasetValidationError("download_date must use YYYY-MM-DD format.") from exc
    return {key: str(value).strip() for key, value in provenance.items()}


def _process_peak_rss_mb() -> float | None:
    """Return process peak resident memory in MiB when the platform exposes it."""
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except (ImportError, AttributeError, OSError):
        return None
    # Linux reports KiB; macOS reports bytes.
    divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
    return round(float(peak) / divisor, 2)


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    text = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            prefix=".sentinelai-", suffix=".json.tmp", delete=False
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def run_recorded_experiment(
    csv_path: str | Path,
    *,
    target_column: str,
    benign_label: str,
    decisions_path: str | Path,
    provenance: dict[str, str],
    output_dir: str | Path,
    random_state: int = 42,
    n_estimators: int = 150,
    max_benign_fpr: float = 0.01,
    chunk_size: int = 50_000,
    group_columns: tuple[str, ...] = (),
    timestamp_column: str | None = None,
    explain: bool = False,
    max_explanation_rows: int = 100,
    external_test_path: str | Path | None = None,
) -> dict[str, Any]:
    """Inspect, review, train and persist one fully described experiment."""
    source_path = Path(csv_path).expanduser()
    if not source_path.exists() or not source_path.is_file():
        raise DatasetValidationError(f"Dataset file does not exist: {source_path}")

    provenance_record = _validate_provenance(provenance)
    inspection = inspect_csv(source_path, target_column, chunk_size=chunk_size)
    if max_explanation_rows < 1 or max_explanation_rows > 500:
        raise DatasetValidationError("max_explanation_rows must be between 1 and 500.")
    if not inspection["ready_for_training"]:
        raise DatasetValidationError(
            "Dataset failed basic label checks. Resolve missing/blank labels and "
            "ensure at least two classes before training."
        )

    decisions, excluded_columns = load_feature_decisions(
        decisions_path, inspection["feature_schema_audit"]["findings"]
    )

    # Load only after the chunked inspection has passed. Training requires the
    # full labelled table; no implicit sampling or row truncation is performed.
    try:
        frame = pd.read_csv(
            source_path, encoding="utf-8-sig", names=inspection["columns"],
            header=0, low_memory=False, skipinitialspace=True
        )
    except (OSError, UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise DatasetValidationError(f"Could not load the inspected CSV for training: {exc}") from exc

    frame.columns = [str(column).strip() for column in frame.columns]
    if list(frame.columns) != inspection["columns"]:
        raise DatasetValidationError(
            "The loaded CSV schema differs from the inspected schema; refusing to train."
        )
    if len(frame) != inspection["row_count"]:
        raise DatasetValidationError(
            "The CSV row count changed after inspection; refusing to train."
        )

    labels = frame[target_column].astype("string").str.strip()
    if labels.isna().any() or labels.eq("").any():
        raise DatasetValidationError("Target labels changed or contain missing values after inspection.")

    features = frame.drop(columns=[target_column]).copy()
    numeric_columns = features.select_dtypes(include=["number"]).columns
    if len(numeric_columns):
        features.loc[:, numeric_columns] = features.loc[:, numeric_columns].replace(
            [np.inf, -np.inf], np.nan
        )
    retained_feature_columns = [
        column for column in features.columns if column not in excluded_columns
    ]

    external_test_inspection = None
    external_test_file = None
    if external_test_path is not None:
        external_test_file = Path(external_test_path).expanduser()
        if not external_test_file.exists() or not external_test_file.is_file():
            raise DatasetValidationError(
                f"External test dataset does not exist: {external_test_file}"
            )
        external_test_inspection = inspect_csv(
            external_test_file, target_column, chunk_size=chunk_size
        )
        if external_test_inspection["columns"] != inspection["columns"]:
            raise DatasetValidationError(
                "The external test CSV schema or column order differs from the training CSV."
            )
        try:
            external_frame = pd.read_csv(
                external_test_file, encoding="utf-8-sig",
                names=inspection["columns"], header=0,
                low_memory=False, skipinitialspace=True,
            )
        except (OSError, UnicodeDecodeError, pd.errors.ParserError) as exc:
            raise DatasetValidationError(
                f"Could not load the external test CSV: {exc}"
            ) from exc
        external_frame.columns = [str(column).strip() for column in external_frame.columns]
        if list(external_frame.columns) != inspection["columns"]:
            raise DatasetValidationError("External test columns changed during loading.")
        if len(external_frame) != external_test_inspection["row_count"]:
            raise DatasetValidationError("External test row count changed after inspection.")

        external_labels = external_frame[target_column].astype("string").str.strip()
        if external_labels.isna().any() or external_labels.eq("").any():
            raise DatasetValidationError("External test target labels contain missing or blank values.")
        external_features = external_frame.drop(columns=[target_column]).copy()
        if list(external_features.columns) != list(features.columns):
            raise DatasetValidationError("External test feature columns do not match the training features.")
        external_numeric = external_features.select_dtypes(include=["number"]).columns
        if len(external_numeric):
            external_features.loc[:, external_numeric] = external_features.loc[:, external_numeric].replace(
                [np.inf, -np.inf], np.nan
            )

        train_fingerprints = pd.util.hash_pandas_object(
            features.loc[:, retained_feature_columns], index=False, categorize=True
        ).to_numpy(dtype=np.uint64)
        test_fingerprints = pd.util.hash_pandas_object(
            external_features.loc[:, retained_feature_columns], index=False, categorize=True
        ).to_numpy(dtype=np.uint64)
        test_fingerprint_set = np.unique(test_fingerprints)
        overlap_mask = np.isin(train_fingerprints, test_fingerprint_set)
        removed_overlap_rows = int(overlap_mask.sum())

        # Preserve the official test partition. Remove exact model-feature
        # duplicates from the training partition rather than allowing them to
        # inflate external-holdout performance.
        frame = frame.loc[~overlap_mask].reset_index(drop=True)
        labels = labels.loc[~overlap_mask].reset_index(drop=True)
        features = features.loc[~overlap_mask].reset_index(drop=True)
        train_fingerprints = train_fingerprints[~overlap_mask]

        conflicting_label_groups = {}
        for name, fingerprints, target_values in (
            ("training", train_fingerprints, labels),
            ("external_test", test_fingerprints, external_labels),
        ):
            label_counts = pd.DataFrame({
                "group": fingerprints, "label": target_values.to_numpy()
            }).groupby("group", observed=True)["label"].nunique()
            conflicting_groups = set(label_counts.index[label_counts > 1].tolist())
            conflicting_label_groups[name] = {
                "groups": int(len(conflicting_groups)),
                "rows": int(np.isin(fingerprints, list(conflicting_groups)).sum()),
                "handling": "retained together within one split and flagged for review; not silently relabelled or removed",
            }

        validation_splitter = GroupShuffleSplit(
            n_splits=1, test_size=0.15, random_state=random_state
        )
        try:
            train_indices, validation_indices = next(
                validation_splitter.split(
                    np.arange(len(labels)), labels, train_fingerprints
                )
            )
        except ValueError as exc:
            raise DatasetValidationError(
                "Could not create a group-aware train/validation split inside the official training partition."
            ) from exc

        expected_classes = set(labels.astype(str).unique())
        for split_name, split_labels in (
            ("training", labels.iloc[train_indices]),
            ("validation", labels.iloc[validation_indices]),
            ("official test", external_labels),
        ):
            missing_classes = sorted(expected_classes - set(split_labels.astype(str).unique()))
            if missing_classes:
                raise DatasetValidationError(
                    f"The {split_name} partition is missing classes: "
                    + ", ".join(missing_classes)
                )

        training_rows_after_overlap = len(features)
        features = pd.concat([features, external_features], ignore_index=True)
        labels = pd.concat(
            [labels.reset_index(drop=True), external_labels.reset_index(drop=True)],
            ignore_index=True,
        )
        frame = pd.concat([frame, external_frame], ignore_index=True)
        test_indices = np.arange(training_rows_after_overlap, len(features))
        split = {
            "train": np.sort(train_indices),
            "validation": np.sort(validation_indices),
            "test": test_indices,
            "random_state": int(random_state),
            "method": (
                "official external holdout: group-aware train/validation split "
                "within the supplied training partition; exact feature overlaps "
                "with the untouched official test partition removed from training"
            ),
            "fractions": {
                "train_within_official_training_partition": 0.85,
                "validation_within_official_training_partition": 0.15,
            },
            "row_counts": {
                "train": int(len(train_indices)),
                "validation": int(len(validation_indices)),
                "test": int(len(test_indices)),
                "total": int(len(features)),
                "official_training_rows_before_overlap_removal": int(len(train_fingerprints) + removed_overlap_rows),
                "training_rows_removed_for_test_overlap": removed_overlap_rows,
            },
            "class_counts": {
                split_name: {
                    str(label): int(count)
                    for label, count in labels.iloc[indices].value_counts().sort_index().items()
                }
                for split_name, indices in (
                    ("train", train_indices),
                    ("validation", validation_indices),
                    ("test", test_indices),
                )
            },
            "group_counts": {
                "training_partition_after_overlap_removal": int(pd.Series(train_fingerprints).nunique()),
                "train": int(pd.Series(train_fingerprints[train_indices]).nunique()),
                "validation": int(pd.Series(train_fingerprints[validation_indices]).nunique()),
                "official_test": int(pd.Series(test_fingerprints).nunique()),
            },
            "cross_partition_feature_overlap_after_filtering": 0,
            "conflicting_label_feature_groups": conflicting_label_groups,
            "official_test_partition_preserved": True,
            "limitations": [
                "The supplied official test partition is held out from model fitting and threshold selection.",
                "Exact feature-vector overlaps between official training and test were removed from training.",
                "Feature-fingerprint grouping does not prove capture/session independence.",
                "Some identical feature vectors may have conflicting labels; these groups are kept within one split and explicitly flagged.",
                "This benchmark reflects its documented laboratory collection environment, not current live traffic.",
            ],
        }
    else:
        group_fingerprints = pd.util.hash_pandas_object(
            features.loc[:, retained_feature_columns], index=False, categorize=True
        ).to_numpy(dtype=np.uint64)
        group_label_counts = pd.DataFrame({
            "group": group_fingerprints,
            "label": labels.to_numpy(),
        }).groupby("group", observed=True)["label"].nunique()
        if (group_label_counts > 1).any():
            raise DatasetValidationError(
                "Identical model-feature vectors have conflicting target labels. "
                "Resolve these ambiguous records before training."
            )
        split = create_stratified_split(
            labels, random_state=random_state, groups=group_fingerprints
        )
    leakage_audit = audit_dataset_leakage(
        frame,
        target_column=target_column,
        split=split,
        group_columns=group_columns,
        timestamp_column=timestamp_column,
        duplicate_feature_columns=retained_feature_columns,
    )

    experiment = run_baseline_experiment(
        features,
        labels,
        split,
        benign_label=benign_label,
        excluded_columns=excluded_columns,
        random_state=random_state,
        n_estimators=n_estimators,
        max_benign_fpr=max_benign_fpr,
    )

    split_metadata = {
        key: value for key, value in split.items()
        if key not in {"train", "validation", "test"}
    }
    run_timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    external_hash_prefix = f"-{external_test_inspection['sha256'][:8]}" if external_test_inspection else ""
    run_id = f"{inspection['sha256'][:8]}{external_hash_prefix}-{run_timestamp}"
    destination = Path(output_dir).expanduser()
    destination.mkdir(parents=True, exist_ok=True)
    model_name = f"sentinelai-{run_id}.joblib"
    summary_name = f"sentinelai-{run_id}.json"
    model_path = destination / model_name
    summary_path = destination / summary_name

    temporary_model: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=destination, prefix=".sentinelai-", suffix=".joblib.tmp", delete=False
        ) as temporary:
            temporary_model = Path(temporary.name)
        joblib.dump(experiment["model"], temporary_model)
        os.replace(temporary_model, model_path)
        temporary_model = None

        record = {
            "run_id": run_id,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "dataset_provenance": {
                **provenance_record,
                "selected_file": source_path.name,
                "file_size_bytes": inspection["file_size_bytes"],
                "sha256": inspection["sha256"],
                **({
                    "external_test_file": external_test_file.name,
                    "external_test_file_size_bytes": external_test_inspection["file_size_bytes"],
                    "external_test_sha256": external_test_inspection["sha256"],
                } if external_test_inspection else {}),
            },
            "dataset_inspection": inspection,
            "external_test_dataset_inspection": external_test_inspection,
            "feature_review": {
                "decisions": decisions,
                "excluded_columns": list(excluded_columns),
                "unflagged_features_retained_by_default": True,
            },
            "split": split_metadata,
            "leakage_audit": leakage_audit,
            "experiment": experiment["summary"],
            "runtime_environment": {
                "python_version": platform.python_version(),
                "platform": platform.platform(),
                "process_peak_rss_mb": _process_peak_rss_mb(),
                "resource_measurement_note": "Process high-water RSS in this experiment process; not an isolated per-model memory measurement.",
            },
            "artifacts": {
                "model_file": model_name,
                "model_sha256": calculate_sha256(model_path),
                "summary_file": summary_name,
                "serialization": "joblib; load only artifacts from trusted sources",
            },
            "research_status": "experiment_recorded_not_independently_audited",
            "interpretation_warning": (
                "Metrics are results of this recorded run, not proof of production "
                "security. Review duplicate/capture/time leakage, dataset licence, "
                "feature semantics and experimental assumptions before reporting."
            ),
        }
        if explain:
            from sentinelai_ml.explainability import explain_pipeline_predictions

            model_features = features.drop(columns=list(excluded_columns))
            train_features = model_features.iloc[split["train"]]
            test_features = model_features.iloc[split["test"]]
            probabilities = experiment["model"].predict_proba(test_features)
            classifier = experiment["model"].named_steps["classifier"]
            class_names = np.asarray(classifier.classes_).astype(str)
            benign_positions = np.flatnonzero(class_names == benign_label)
            if len(benign_positions) != 1:
                raise DatasetValidationError("The selected model does not expose the configured benign class.")
            attack_scores = 1.0 - probabilities[:, int(benign_positions[0])]
            selected_positions = np.argsort(attack_scores)[::-1][:max_explanation_rows]
            explanation_rows = test_features.iloc[selected_positions]
            predicted_classes = class_names[np.argmax(probabilities[selected_positions], axis=1)].tolist()
            explanation = explain_pipeline_predictions(
                experiment["model"],
                train_features,
                explanation_rows,
                target_classes=predicted_classes,
                top_k=10,
                max_background_rows=100,
            )
            record["explainability"] = {
                **explanation,
                "sample_scope": "Highest-scoring held-out test rows",
                "sample_limit": max_explanation_rows,
            }

        _atomic_write_json(summary_path, record)
    except Exception:
        if model_path.exists() and not summary_path.exists():
            model_path.unlink()
        raise
    finally:
        if temporary_model and temporary_model.exists():
            temporary_model.unlink()

    return {
        "run_id": run_id,
        "model_path": str(model_path),
        "summary_path": str(summary_path),
        "summary": record,
    }

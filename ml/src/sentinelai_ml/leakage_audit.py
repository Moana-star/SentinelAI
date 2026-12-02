"""Dataset-specific duplicate, group and temporal leakage diagnostics."""
from __future__ import annotations

from typing import Any, Iterable
import numpy as np
import pandas as pd
from sentinelai_ml.dataset import DatasetValidationError

_SPLITS = ("train", "validation", "test")


def _fingerprints(frame: pd.DataFrame) -> pd.Series:
    try:
        return pd.util.hash_pandas_object(frame, index=False, categorize=True)
    except (TypeError, ValueError) as exc:
        raise DatasetValidationError("Could not fingerprint selected columns.") from exc


def audit_dataset_leakage(
    data: pd.DataFrame,
    *,
    target_column: str,
    split: dict[str, Any] | None = None,
    group_columns: Iterable[str] = (),
    timestamp_column: str | None = None,
    duplicate_feature_columns: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Report duplicate, group and temporal risks; never modify rows or splits."""
    if not isinstance(data, pd.DataFrame) or data.empty:
        raise DatasetValidationError("A non-empty pandas DataFrame is required.")
    if data.columns.has_duplicates:
        raise DatasetValidationError("Dataset columns must be unique.")
    if target_column not in data.columns:
        raise DatasetValidationError(f"Target column '{target_column}' was not found.")

    groups = list(group_columns)
    features = list(duplicate_feature_columns) if duplicate_feature_columns is not None else [
        column for column in data.columns if column != target_column
    ]
    requested = groups + ([timestamp_column] if timestamp_column else []) + features
    missing = sorted(set(requested) - set(data.columns))
    if missing:
        raise DatasetValidationError("Audit columns were not found: " + ", ".join(missing))
    if not features:
        raise DatasetValidationError("At least one feature column is required.")
    if target_column in features:
        raise DatasetValidationError("Duplicate feature columns must exclude the target column.")

    full_hash = _fingerprints(data)
    feature_hash = _fingerprints(data.loc[:, features])
    report: dict[str, Any] = {
        "row_count": int(len(data)),
        "target_column": target_column,
        "duplicate_feature_columns": features,
        "group_columns": groups,
        "timestamp_column": timestamp_column,
        "split_supplied": split is not None,
        "duplicates": {
            "full_record_repeated_rows_after_first": int(full_hash.duplicated().sum()),
            "feature_repeated_rows_after_first": int(feature_hash.duplicated().sum()),
            "full_record_duplicate_groups": int(full_hash.value_counts().gt(1).sum()),
            "feature_duplicate_groups": int(feature_hash.value_counts().gt(1).sum()),
        },
        "findings": [],
        "limitations": [
            "Duplicate fingerprints are diagnostic, not proof of leakage.",
            "Identical feature rows may be legitimate repeated network behaviour.",
            "Group and timestamp semantics require dataset-documentation review.",
            "No rows, columns or split assignments are changed.",
            "A clean report does not prove all forms of leakage are absent.",
        ],
    }
    if report["duplicates"]["feature_repeated_rows_after_first"]:
        report["findings"].append({
            "severity": "review", "category": "repeated_feature_rows",
            "count": report["duplicates"]["feature_repeated_rows_after_first"],
            "message": "Repeated feature vectors need review to distinguish duplicate flows from legitimate repeated behaviour.",
        })

    indices_by_split = None
    if split is not None:
        if any(name not in split for name in _SPLITS):
            raise DatasetValidationError("Split must contain train, validation and test indices.")
        indices_by_split = {}
        for name in _SPLITS:
            raw = np.asarray(split[name])
            if raw.ndim != 1 or not np.issubdtype(raw.dtype, np.integer):
                raise DatasetValidationError(f"{name} indices must be one-dimensional integers.")
            if len(raw) == 0 or np.any(raw < 0) or np.any(raw >= len(data)):
                raise DatasetValidationError(f"{name} indices are empty or outside the dataset.")
            if len(np.unique(raw)) != len(raw):
                raise DatasetValidationError(f"{name} indices contain duplicates.")
            indices_by_split[name] = raw.astype(int)
        combined = np.concatenate([indices_by_split[name] for name in _SPLITS])
        if len(combined) != len(data) or len(np.unique(combined)) != len(data):
            raise DatasetValidationError("Split indices must be disjoint and cover every dataset row.")

        split_hashes: dict[int, set[str]] = {}
        for name, indices in indices_by_split.items():
            for fingerprint in feature_hash.iloc[indices].tolist():
                split_hashes.setdefault(int(fingerprint), set()).add(name)
        spanning = [names for names in split_hashes.values() if len(names) > 1]
        report["cross_split_feature_duplicates"] = {
            "duplicate_groups_spanning_splits": len(spanning),
            "affected_split_pairs": {
                "train_validation": sum({"train", "validation"}.issubset(names) for names in spanning),
                "train_test": sum({"train", "test"}.issubset(names) for names in spanning),
                "validation_test": sum({"validation", "test"}.issubset(names) for names in spanning),
            },
        }
        if spanning:
            report["findings"].append({
                "severity": "high", "category": "feature_duplicates_across_splits",
                "count": len(spanning),
                "message": "Identical feature vectors occur in multiple splits; investigate before interpreting test performance.",
            })

    if groups:
        group_hash = _fingerprints(data.loc[:, groups])
        counts = group_hash.value_counts()
        group_report = {
            "columns": groups,
            "repeated_group_rows_after_first": int(group_hash.duplicated().sum()),
            "unique_groups": int(group_hash.nunique()),
            "group_size_max": int(counts.max()) if len(counts) else 0,
        }
        if indices_by_split is not None:
            group_splits: dict[int, set[str]] = {}
            for name, indices in indices_by_split.items():
                for fingerprint in group_hash.iloc[indices].tolist():
                    group_splits.setdefault(int(fingerprint), set()).add(name)
            overlap = [names for names in group_splits.values() if len(names) > 1]
            group_report["groups_spanning_splits"] = len(overlap)
            if overlap:
                report["findings"].append({
                    "severity": "high", "category": "group_identifiers_across_splits",
                    "count": len(overlap),
                    "message": "A specified group identifier occurs in multiple splits; assess a justified group-aware evaluation.",
                })
        report["group_overlap"] = group_report

    if timestamp_column:
        parsed = pd.to_datetime(data[timestamp_column], errors="coerce", utc=True)
        temporal = {
            "column": timestamp_column,
            "unparseable_or_missing_rows": int(parsed.isna().sum()),
            "minimum_utc": parsed.min().isoformat() if parsed.notna().any() else None,
            "maximum_utc": parsed.max().isoformat() if parsed.notna().any() else None,
        }
        if indices_by_split is not None:
            ranges = {}
            for name, indices in indices_by_split.items():
                values = parsed.iloc[indices].dropna()
                ranges[name] = {
                    "minimum_utc": values.min().isoformat() if len(values) else None,
                    "maximum_utc": values.max().isoformat() if len(values) else None,
                }
            ordered = all(
                ranges[left]["maximum_utc"] is not None
                and ranges[right]["minimum_utc"] is not None
                and ranges[left]["maximum_utc"] < ranges[right]["minimum_utc"]
                for left, right in (("train", "validation"), ("validation", "test"))
            )
            temporal["split_ranges"] = ranges
            temporal["chronologically_ordered_non_overlapping"] = bool(ordered)
            if not ordered:
                report["findings"].append({
                    "severity": "review", "category": "temporal_split_overlap_or_order",
                    "count": 1,
                    "message": "The proposed split is not strictly ordered train then validation then test by this timestamp.",
                })
        if parsed.isna().any():
            report["findings"].append({
                "severity": "review", "category": "timestamp_parse_failures",
                "count": int(parsed.isna().sum()),
                "message": "Some timestamps are missing or could not be parsed.",
            })
        report["temporal"] = temporal

    report["review_required"] = bool(report["findings"])
    return report

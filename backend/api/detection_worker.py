"""Process approved, queued SentinelAI experiments outside HTTP requests."""
from __future__ import annotations

import hashlib
import json
import joblib
import shutil
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import connection, transaction
from django.utils import timezone

ML_SOURCE = settings.BASE_DIR.parent / "ml" / "src"
if str(ML_SOURCE) not in sys.path:
    sys.path.insert(0, str(ML_SOURCE))

import numpy as np
import pandas as pd

from sentinelai_ml.explainability import explain_pipeline_predictions
from sentinelai_ml.runner import run_recorded_experiment
from sentinelai_ml.splitting import create_stratified_split

from .models import Alert, AuditEvent, DatasetRecord, DetectionRun


MAX_ALERTS_PER_RUN = 100
MAX_SHAP_BACKGROUND_ROWS = 100
MAX_SHAP_EXPLANATION_ROWS = 100


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def claim_next_run(run_id: str | None = None) -> DetectionRun | None:
    """Atomically claim one queued run; PostgreSQL workers skip locked rows."""
    with transaction.atomic():
        queryset = DetectionRun.objects.filter(
            status=DetectionRun.Status.QUEUED
        ).select_related("dataset", "created_by").order_by("created_at")
        if run_id:
            queryset = queryset.filter(pk=run_id)
        if connection.features.has_select_for_update_skip_locked:
            queryset = queryset.select_for_update(skip_locked=True)
        else:
            queryset = queryset.select_for_update()
        run = queryset.first()
        if run is None:
            return None
        run.status = DetectionRun.Status.RUNNING
        run.started_at = timezone.now()
        run.summary = {"worker": {"state": "claimed", "claimed_at": run.started_at.isoformat()}}
        run.save(update_fields=["status", "started_at", "summary", "updated_at"])
        return run


def _severity_for_score(score: float) -> str:
    # Transparent triage bands only; the score is not a calibrated probability.
    if score >= 0.95:
        return Alert.Severity.CRITICAL
    if score >= 0.85:
        return Alert.Severity.HIGH
    if score >= 0.70:
        return Alert.Severity.MEDIUM
    return Alert.Severity.LOW


def _sha256_stored_file(field_file) -> str:
    digest = hashlib.sha256()
    with field_file.open("rb") as stored:
        for chunk in iter(lambda: stored.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _copy_private_dataset(dataset: DatasetRecord, destination: Path) -> None:
    if not dataset.source_file:
        raise ValueError("The approved dataset has no stored CSV file.")
    with dataset.source_file.open("rb") as source, destination.open("wb") as target:
        shutil.copyfileobj(source, target, length=1024 * 1024)


def process_detection_run(run: DetectionRun) -> dict:
    """Train/evaluate one approved dataset, persist the model, and explain test alerts."""
    dataset = run.dataset
    if dataset.status != DatasetRecord.Status.APPROVED:
        raise ValueError("Dataset research approval is no longer active.")
    if run.model_version != "sentinelai-baseline-v1":
        raise ValueError("Unsupported model version. Queue sentinelai-baseline-v1 only.")

    configuration = run.configuration
    if not isinstance(configuration, dict) or not configuration:
        raise ValueError("This queued run has no experiment configuration. Queue it again with provenance and feature decisions.")

    with tempfile.TemporaryDirectory(prefix="sentinelai-run-") as temporary_directory:
        workspace = Path(temporary_directory)
        csv_path = workspace / "approved-dataset.csv"
        decisions_path = workspace / "feature-decisions.json"
        artifact_directory = workspace / "artifacts"
        _copy_private_dataset(dataset, csv_path)

        source_checksum = _sha256(csv_path)
        if not dataset.sha256 or source_checksum != dataset.sha256:
            raise ValueError("Stored dataset checksum does not match its approved provenance. Re-upload and review the dataset.")

        decisions_path.write_text(
            json.dumps(configuration["feature_decisions"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        provenance = {
            "dataset_name": dataset.name,
            "dataset_version": configuration["provenance"]["dataset_version"],
            "source_url": configuration["provenance"]["source_url"],
            "licence": configuration["provenance"]["licence"],
            "download_date": configuration["provenance"]["download_date"],
        }
        experiment = run_recorded_experiment(
            csv_path,
            target_column=dataset.target_column,
            benign_label=configuration["benign_label"],
            decisions_path=decisions_path,
            provenance=provenance,
            output_dir=artifact_directory,
            random_state=configuration.get("random_state", 42),
            n_estimators=configuration.get("n_estimators", 150),
            max_benign_fpr=configuration.get("max_benign_fpr", 0.01),
        )

        if _sha256(csv_path) != dataset.sha256:
            raise ValueError("Dataset checksum changed during experiment execution.")

        source_columns = (dataset.validation_report or {}).get("columns")
        frame = pd.read_csv(
            csv_path, encoding="utf-8-sig",
            names=source_columns or None,
            header=0 if source_columns else "infer",
            low_memory=False, skipinitialspace=True,
        )
        if len(frame) != dataset.row_count:
            raise ValueError("Stored dataset row count no longer matches the approved record.")
        labels = frame[dataset.target_column].astype("string").str.strip()
        features = frame.drop(columns=[dataset.target_column]).copy()
        numeric_columns = features.select_dtypes(include=["number"]).columns
        if len(numeric_columns):
            features.loc[:, numeric_columns] = features.loc[:, numeric_columns].replace(
                [np.inf, -np.inf], np.nan
            )
        excluded = experiment["summary"]["feature_review"]["excluded_columns"]
        features = features.drop(columns=excluded)
        group_fingerprints = pd.util.hash_pandas_object(
            features, index=False, categorize=True
        ).to_numpy(dtype=np.uint64)
        split = create_stratified_split(
            labels,
            random_state=configuration.get("random_state", 42),
            groups=group_fingerprints,
        )
        train_features = features.iloc[split["train"]]
        test_features = features.iloc[split["test"]]
        fitted_model = joblib.load(experiment["model_path"])
        classifier = fitted_model.named_steps["classifier"]
        class_names = np.asarray(classifier.classes_).astype(str)
        benign_label = configuration["benign_label"]
        benign_positions = np.flatnonzero(class_names == benign_label)
        if len(benign_positions) != 1:
            raise ValueError("The fitted model does not contain the configured benign class.")
        benign_index = int(benign_positions[0])

        test_probabilities = fitted_model.predict_proba(test_features)
        attack_scores = 1.0 - test_probabilities[:, benign_index]
        threshold = float(
            experiment["summary"]["experiment"]["threshold_selection"]["selected_threshold"]
        )
        attack_class_indices = np.flatnonzero(class_names != benign_label)
        if not len(attack_class_indices):
            raise ValueError("The fitted model has no attack class.")
        attack_class_names = class_names[attack_class_indices]
        best_attack_columns = np.argmax(
            test_probabilities[:, attack_class_indices], axis=1
        )
        predicted_attack_labels = attack_class_names[best_attack_columns]

        alert_positions = np.flatnonzero(attack_scores >= threshold)
        if len(alert_positions):
            ranked_positions = alert_positions[
                np.argsort(attack_scores[alert_positions])[::-1]
            ]
            selected_positions = ranked_positions[:MAX_ALERTS_PER_RUN]
            explained_rows = test_features.iloc[selected_positions]
            target_classes = predicted_attack_labels[selected_positions].tolist()
        else:
            selected_positions = np.array([], dtype=int)
            # Still calculate a bounded global explanation when no attack alert
            # crosses the validation-selected threshold.
            explanation_sample_size = min(25, len(test_features))
            explained_rows = test_features.iloc[:explanation_sample_size]
            target_classes = classifier.predict(
                fitted_model.named_steps["preprocessing"].transform(explained_rows)
            ).astype(str).tolist()

        explanation_result = explain_pipeline_predictions(
            fitted_model,
            train_features,
            explained_rows,
            target_classes=target_classes,
            top_k=5,
            max_background_rows=MAX_SHAP_BACKGROUND_ROWS,
        )

        alerts = []
        per_record_explanations = explanation_result["records"]
        for explanation_index, position in enumerate(selected_positions):
            score = float(attack_scores[int(position)])
            original_row_index = int(split["test"][int(position)])
            alerts.append(Alert(
                detection_run=run,
                record_reference=original_row_index + 1,
                predicted_label=str(predicted_attack_labels[int(position)]),
                severity=_severity_for_score(score),
                confidence=Decimal(f"{score:.6f}"),
                explanation={
                    "explanation_type": "SHAP model-behaviour attribution",
                    "shap": per_record_explanations[explanation_index],
                    "score": {
                        "value": score,
                        "meaning": "1 - model probability assigned to the benign class",
                        "calibrated": False,
                    },
                    "severity_rule": "Triage bands: >=0.95 critical, >=0.85 high, >=0.70 medium, otherwise low; not a validated impact score.",
                    "record_reference_note": "One-based data-row number in the original CSV, excluding the header.",
                },
            ))

        run_manifest = experiment["summary"]
        run_manifest["inference"] = {
            "evaluated_test_rows": int(len(test_features)),
            "alert_threshold": threshold,
            "alerts_created": len(alerts),
            "alerts_truncated": max(0, len(alert_positions) - len(alerts)),
            "alert_storage_limit": MAX_ALERTS_PER_RUN,
            "explanation_method": explanation_result["method"],
            "shap_global_top_features": explanation_result["global_top_features"],
            "shap_explained_rows": explanation_result["explained_records"],
            "shap_sample_scope": (
                "Highest-scoring held-out alert rows" if len(alerts)
                else "First up to 25 held-out test rows; no alert crossed the selected threshold"
            ),
            "score_interpretation": (
                "Attack score is 1 - P(benign) from the fitted classifier. "
                "It is not probability-calibrated and is not proof of malicious activity."
            ),
        }
        run_manifest["research_status"] = "recorded_test_split_predictions_not_live_network_detection"
        run_manifest["limitations"] = list(run_manifest.get("limitations", [])) + [
            "Alerts are generated only from held-out test rows in this labelled benchmark CSV.",
            "No live network traffic is monitored and no network blocking is performed.",
            "Severity is a transparent score-band triage heuristic, not measured incident impact.",
            "Only the highest-scoring alerts up to the configured per-run cap are stored.",
        ]

        artifact_path = Path(experiment["model_path"])
        with artifact_path.open("rb") as artifact:
            run.artifact_file.save(
                f"sentinelai-{run.pk}.joblib", File(artifact), save=False
            )
        expected_artifact_checksum = experiment["summary"]["artifacts"]["model_sha256"]
        stored_artifact_checksum = _sha256_stored_file(run.artifact_file)
        if stored_artifact_checksum != expected_artifact_checksum:
            raise ValueError("Stored model artifact checksum verification failed.")

        with transaction.atomic():
            Alert.objects.bulk_create(alerts)
            run.rows_processed = len(test_features)
            run.summary = {
                "experiment": run_manifest,
                "artifact": {
                    "storage_name": run.artifact_file.name,
                    "sha256": stored_artifact_checksum,
                    "serialization": "joblib; load only trusted model artifacts",
                },
                "alert_count": len(alerts),
                "shap_global_top_features": explanation_result["global_top_features"],
                "worker": {"state": "completed"},
            }
            run.status = DetectionRun.Status.COMPLETED
            run.completed_at = timezone.now()
            run.save(update_fields=[
                "artifact_file", "rows_processed", "summary", "status",
                "completed_at", "updated_at",
            ])
            AuditEvent.objects.create(
                actor=run.created_by,
                action=AuditEvent.Action.CREATE,
                entity_type="DetectionRunResult",
                entity_id=str(run.pk),
                summary=f"Completed experiment run {run.pk}",
                metadata={
                    "dataset_id": str(dataset.pk),
                    "rows_processed": run.rows_processed,
                    "alerts_created": len(alerts),
                    "model_version": run.model_version,
                    "shap_explanations": True,
                },
            )

        return {
            "run_id": str(run.pk),
            "status": run.status,
            "rows_processed": run.rows_processed,
            "alerts_created": len(alerts),
        }


def fail_detection_run(run: DetectionRun, error: Exception) -> None:
    """Persist a bounded failure message without exposing tracebacks to the API."""
    if run.artifact_file:
        run.artifact_file.delete(save=False)
    run.status = DetectionRun.Status.FAILED
    run.completed_at = timezone.now()
    safe_message = (
        str(error)[:500]
        if isinstance(error, ValueError)
        else "The worker encountered an unexpected processing error. Check private worker logs."
    )
    run.summary = {
        "worker": {
            "state": "failed",
            "error_type": type(error).__name__,
            "message": safe_message,
        }
    }
    run.save(update_fields=[
        "artifact_file", "status", "completed_at", "summary", "updated_at"
    ])
    AuditEvent.objects.create(
        actor=run.created_by,
        action=AuditEvent.Action.STATUS_CHANGE,
        entity_type="DetectionRun",
        entity_id=str(run.pk),
        summary=f"Detection run failed: {run.pk}",
        metadata={"error_type": type(error).__name__},
    )

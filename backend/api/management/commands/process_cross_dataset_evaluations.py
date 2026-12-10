from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

ML_SOURCE = settings.BASE_DIR.parent / "ml" / "src"
if str(ML_SOURCE) not in sys.path:
    sys.path.insert(0, str(ML_SOURCE))

from sentinelai_ml.runner import run_recorded_experiment

from api.models import AuditEvent, CrossDatasetEvaluation, DatasetRecord, UserNotification
from api.notifications import notify_user


def _checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _copy_private_file(field_file, destination: Path) -> None:
    if not field_file:
        raise ValueError("An approved dataset is missing its private CSV.")
    with field_file.open("rb") as source, destination.open("wb") as target:
        shutil.copyfileobj(source, target, length=1024 * 1024)


def _claim_evaluation():
    with transaction.atomic():
        queryset = CrossDatasetEvaluation.objects.filter(
            status=CrossDatasetEvaluation.Status.QUEUED
        ).select_related("source_dataset", "target_dataset", "created_by").order_by("created_at")
        queryset = queryset.select_for_update(skip_locked=True) if connection.features.has_select_for_update_skip_locked else queryset.select_for_update()
        evaluation = queryset.first()
        if evaluation is None:
            return None
        evaluation.status = CrossDatasetEvaluation.Status.RUNNING
        evaluation.started_at = timezone.now()
        evaluation.summary = {"worker": {"state": "claimed", "claimed_at": evaluation.started_at.isoformat()}}
        evaluation.save(update_fields=["status", "started_at", "summary", "updated_at"])
        return evaluation


def _process(evaluation: CrossDatasetEvaluation) -> None:
    source = evaluation.source_dataset
    target = evaluation.target_dataset
    if evaluation.model_version != "sentinelai-baseline-v1":
        raise ValueError("Unsupported cross-dataset model version.")
    if source.status != DatasetRecord.Status.APPROVED or target.status != DatasetRecord.Status.APPROVED:
        raise ValueError("Both datasets must remain research-approved until evaluation completes.")
    if source.target_column != target.target_column:
        raise ValueError("The source and target datasets use different target-column names.")

    source_labels = set((source.validation_report or {}).get("class_distribution", {}))
    target_labels = set((target.validation_report or {}).get("class_distribution", {}))
    if not source_labels or source_labels != target_labels:
        raise ValueError(
            "The source and target datasets must have the same reviewed class-label set. "
            "No automatic label mapping is performed."
        )

    configuration = evaluation.configuration
    if not isinstance(configuration, dict):
        raise ValueError("Cross-dataset evaluation configuration is invalid.")

    with tempfile.TemporaryDirectory(prefix="sentinelai-cross-dataset-") as temporary:
        workspace = Path(temporary)
        source_path = workspace / "source.csv"
        target_path = workspace / "target.csv"
        decisions_path = workspace / "feature-decisions.json"
        output_path = workspace / "output"
        _copy_private_file(source.source_file, source_path)
        _copy_private_file(target.source_file, target_path)

        source_checksum = _checksum(source_path)
        target_checksum = _checksum(target_path)
        if not source.sha256 or source_checksum != source.sha256:
            raise ValueError("Source dataset checksum differs from its approved record.")
        if not target.sha256 or target_checksum != target.sha256:
            raise ValueError("Target dataset checksum differs from its approved record.")

        decisions_path.write_text(
            json.dumps(configuration["feature_decisions"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        provenance_input = configuration["provenance"]
        provenance = {
            "dataset_name": source.name,
            "dataset_version": provenance_input["dataset_version"],
            "source_url": provenance_input["source_url"],
            "licence": provenance_input["licence"],
            "download_date": provenance_input["download_date"],
        }
        result = run_recorded_experiment(
            source_path,
            target_column=source.target_column,
            benign_label=configuration["benign_label"],
            decisions_path=decisions_path,
            provenance=provenance,
            output_dir=output_path,
            random_state=configuration.get("random_state", 42),
            n_estimators=configuration.get("n_estimators", 150),
            max_benign_fpr=configuration.get("max_benign_fpr", 0.01),
            external_test_path=target_path,
        )

        summary = result["summary"]
        external = summary.get("external_test_dataset_inspection") or {}
        if external.get("sha256") != target_checksum:
            raise ValueError("The recorded external-test checksum does not match the approved target dataset.")
        expected_artifact_checksum = (summary.get("artifacts") or {}).get("model_sha256")
        model_path = Path(result["model_path"])
        if not model_path.is_file() or _checksum(model_path) != expected_artifact_checksum:
            raise ValueError("The trained model artifact failed checksum verification.")

        with model_path.open("rb") as artifact:
            evaluation.artifact_file.save(
                f"sentinelai-cross-{evaluation.pk}.joblib", File(artifact), save=False
            )
        stored_digest = hashlib.sha256()
        with evaluation.artifact_file.open("rb") as stored:
            for chunk in iter(lambda: stored.read(1024 * 1024), b""):
                stored_digest.update(chunk)
        if stored_digest.hexdigest() != expected_artifact_checksum:
            evaluation.artifact_file.delete(save=False)
            raise ValueError("The privately stored cross-dataset model checksum did not verify.")

        summary["cross_dataset_protocol"] = {
            "source_dataset_id": str(source.pk),
            "source_dataset_name": source.name,
            "source_dataset_sha256": source_checksum,
            "target_dataset_id": str(target.pk),
            "target_dataset_name": target.name,
            "target_dataset_sha256": target_checksum,
            "feature_alignment": "exact column names and order required; no automatic mapping",
            "target_semantics": "exact target-column name and reviewed class-label set required; no automatic mapping",
            "target_dataset_provenance": configuration["target_provenance"],
            "training_scope": "source dataset training partition only",
            "threshold_selection_scope": "source dataset validation partition only",
            "external_test_scope": "target dataset held out from model fitting and threshold selection",
        }
        evaluation.summary = summary
        evaluation.status = CrossDatasetEvaluation.Status.COMPLETED
        evaluation.completed_at = timezone.now()
        evaluation.save(update_fields=[
            "artifact_file", "summary", "status", "completed_at", "updated_at"
        ])
        notify_user(
            evaluation.created_by,
            category=UserNotification.Category.RESEARCH,
            title="Cross-dataset evaluation completed",
            message=f"Evaluation {str(evaluation.pk)[:8]} completed. External test metrics are available in the evaluation workspace.",
            action_url="/cross-dataset-evaluation",
        )
        AuditEvent.objects.create(
            actor=evaluation.created_by,
            action=AuditEvent.Action.CREATE,
            entity_type="CrossDatasetEvaluationResult",
            entity_id=str(evaluation.pk),
            summary=f"Completed cross-dataset evaluation: {source.name} → {target.name}",
            metadata={
                "source_dataset_id": str(source.pk),
                "target_dataset_id": str(target.pk),
                "source_sha256": source_checksum,
                "target_sha256": target_checksum,
                "model_version": evaluation.model_version,
            },
        )


class Command(BaseCommand):
    help = "Process a bounded number of queued cross-dataset evaluations outside HTTP requests."

    def add_arguments(self, parser):
        parser.add_argument("--max-evaluations", type=int, default=1)

    def handle(self, *args, **options):
        maximum = options["max_evaluations"]
        if not 1 <= maximum <= 20:
            raise CommandError("--max-evaluations must be between 1 and 20.")
        processed = 0
        failures = 0
        while processed < maximum:
            evaluation = _claim_evaluation()
            if evaluation is None:
                break
            try:
                _process(evaluation)
            except Exception as error:
                if evaluation.artifact_file:
                    evaluation.artifact_file.delete(save=False)
                evaluation.status = CrossDatasetEvaluation.Status.FAILED
                evaluation.completed_at = timezone.now()
                evaluation.summary = {
                    "worker": {"state": "failed"},
                    "error": (
                        str(error)[:500] if isinstance(error, ValueError)
                        else "Unexpected cross-dataset worker failure. Check private worker logs."
                    ),
                }
                evaluation.save(update_fields=[
                    "artifact_file", "status", "completed_at", "summary", "updated_at"
                ])
                notify_user(
                    evaluation.created_by,
                    category=UserNotification.Category.RESEARCH,
                    title="Cross-dataset evaluation failed",
                    message=f"Evaluation {str(evaluation.pk)[:8]} failed. Review its worker error details.",
                    action_url="/cross-dataset-evaluation",
                )
                failures += 1
                self.stderr.write(self.style.ERROR(f"Evaluation {evaluation.pk} failed: {evaluation.summary['error']}"))
            else:
                self.stdout.write(self.style.SUCCESS(f"Cross-dataset evaluation {evaluation.pk} completed."))
            processed += 1
        if not processed:
            self.stdout.write("No queued cross-dataset evaluations were available.")
        if failures:
            raise CommandError(f"{failures} cross-dataset evaluation(s) failed.")

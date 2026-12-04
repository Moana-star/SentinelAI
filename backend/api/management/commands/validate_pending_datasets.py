"""Validate pending private CSV datasets outside HTTP request lifetimes."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import tempfile
from pathlib import Path
from uuid import UUID

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from api.dataset_validation import DatasetUploadError, inspect_uploaded_csv
from api.models import AuditEvent, DatasetRecord


def _download_private_blob(pathname: str, destination: Path) -> int:
    """Stream a private Blob object to disk without buffering it in process memory."""
    from vercel import blob

    async def transfer() -> int:
        written = 0
        async with blob.stream_blob(pathname, access="private") as download:
            if download.metadata.status_code != 200:
                raise RuntimeError("Private dataset Blob could not be retrieved.")
            with destination.open("wb") as output:
                async for chunk in download:
                    written += len(chunk)
                    if written > settings.MAX_DATASET_FILE_BYTES:
                        raise ValueError("Dataset exceeds the configured validation size limit.")
                    output.write(chunk)
        return written

    return asyncio.run(transfer())

def _claim_dataset(
    dataset_id: str | None = None, *, stale_before: str
) -> DatasetRecord | None:
    """Claim one pending direct upload using a database transaction."""
    with transaction.atomic():
        retryable_state = (
            Q(validation_report__validation_state__in=["pending", "failed"])
            | Q(
                validation_report__validation_state="processing",
                validation_report__validation_started_at__lt=stale_before,
            )
        )
        query = DatasetRecord.objects.filter(
            status=DatasetRecord.Status.PENDING,
            source_file__startswith="sentinelai/pending/",
        ).filter(retryable_state).order_by("created_at")
        if dataset_id:
            query = query.filter(pk=dataset_id)
        if connection.features.has_select_for_update_skip_locked:
            query = query.select_for_update(skip_locked=True)
        else:
            query = query.select_for_update()
        dataset = query.first()
        if dataset is None:
            return None
        report = dict(dataset.validation_report or {})
        report["validation_state"] = "processing"
        report["validation_started_at"] = timezone.now().isoformat()
        dataset.validation_report = report
        dataset.save(update_fields=["validation_report", "updated_at"])
        return dataset


def _validate_dataset(dataset: DatasetRecord) -> dict:
    if not dataset.source_file:
        raise ValueError("Dataset has no private source file.")
    expected_size = int((dataset.validation_report or {}).get("file_size_bytes", 0))
    if expected_size <= 0 or expected_size > settings.MAX_DATASET_FILE_BYTES:
        raise ValueError("Dataset size is missing or outside the configured limit.")

    with tempfile.TemporaryDirectory(prefix="sentinelai-validation-") as directory:
        csv_path = Path(directory) / "dataset.csv"
        actual_size = _download_private_blob(dataset.source_file.name, csv_path)
        if actual_size != expected_size:
            raise ValueError("Downloaded Blob size differs from the registered upload size.")

        with csv_path.open("rb") as raw:
            uploaded = File(raw, name=dataset.file_name)
            report = inspect_uploaded_csv(
                uploaded, target_column=dataset.target_column
            )

    if report["sha256"] == "":
        raise ValueError("CSV checksum could not be calculated.")
    return report


class Command(BaseCommand):
    help = "Stream and validate pending private CSV uploads outside web requests."

    def add_arguments(self, parser):
        parser.add_argument("--dataset-id", help="Validate one pending dataset UUID.")
        parser.add_argument(
            "--max-datasets", type=int, default=1,
            help="Maximum datasets to claim in one-shot mode (1-100).",
        )
        parser.add_argument(
            "--stale-after-minutes", type=int, default=30,
            help="Reclaim interrupted processing claims older than this many minutes (5-1440).",
        )

    def handle(self, *args, **options):
        dataset_id = options["dataset_id"]
        if dataset_id:
            try:
                UUID(dataset_id)
            except ValueError as exc:
                raise CommandError("--dataset-id must be a valid UUID.") from exc
        maximum = options["max_datasets"]
        if not 1 <= maximum <= 100:
            raise CommandError("--max-datasets must be between 1 and 100.")
        stale_minutes = options["stale_after_minutes"]
        if not 5 <= stale_minutes <= 1440:
            raise CommandError("--stale-after-minutes must be between 5 and 1440.")
        stale_before = (
            timezone.now() - timedelta(minutes=stale_minutes)
        ).isoformat()

        processed = failures = 0
        while processed < maximum:
            dataset = _claim_dataset(dataset_id, stale_before=stale_before)
            if dataset is None:
                break
            self.stdout.write(f"Validating dataset {dataset.pk}: {dataset.name}")
            try:
                report = _validate_dataset(dataset)
            except DatasetUploadError as error:
                dataset.status = DatasetRecord.Status.PENDING
                dataset.validation_report = {
                    "validation_state": "completed",
                    "basic_checks_passed": False,
                    "file_size_bytes": (dataset.validation_report or {}).get("file_size_bytes"),
                    "message": str(error),
                }
                dataset.save(update_fields=["status", "validation_report", "updated_at"])
                AuditEvent.objects.create(
                    actor=dataset.created_by,
                    action=AuditEvent.Action.STATUS_CHANGE,
                    entity_type="DatasetRecord",
                    entity_id=str(dataset.pk),
                    summary=f"CSV validation checks did not pass: {dataset.name}",
                    metadata={"validation_state": "completed", "basic_checks_passed": False},
                )
                failures += 1
                self.stderr.write(self.style.WARNING(f"Checks not passed: {error}"))
            except Exception as error:
                report = dict(dataset.validation_report or {})
                report.update({
                    "validation_state": "failed",
                    "message": "Validation could not complete. Retry after checking private storage and worker logs.",
                    "error_type": type(error).__name__,
                })
                dataset.validation_report = report
                dataset.save(update_fields=["validation_report", "updated_at"])
                failures += 1
                self.stderr.write(self.style.ERROR(
                    f"Dataset {dataset.pk} failed ({type(error).__name__})."
                ))
            else:
                dataset.sha256 = report["sha256"]
                dataset.row_count = report["row_count"]
                dataset.feature_count = report["feature_count"]
                dataset.target_column = report["target_column"]
                dataset.status = (
                    DatasetRecord.Status.VALIDATED
                    if report["basic_checks_passed"]
                    else DatasetRecord.Status.PENDING
                )
                report["validation_state"] = "completed"
                report["file_size_bytes"] = (dataset.validation_report or {}).get("file_size_bytes")
                dataset.validation_report = report
                dataset.save(update_fields=[
                    "sha256", "row_count", "feature_count", "target_column",
                    "status", "validation_report", "updated_at",
                ])
                AuditEvent.objects.create(
                    actor=dataset.created_by,
                    action=AuditEvent.Action.STATUS_CHANGE,
                    entity_type="DatasetRecord",
                    entity_id=str(dataset.pk),
                    summary=f"Completed CSV validation: {dataset.name}",
                    metadata={
                        "sha256": dataset.sha256,
                        "row_count": dataset.row_count,
                        "feature_count": dataset.feature_count,
                        "basic_checks_passed": report["basic_checks_passed"],
                    },
                )
                self.stdout.write(self.style.SUCCESS(
                    f"Validated {dataset.pk}: {dataset.row_count} rows, "
                    f"{dataset.feature_count} features; basic checks "
                    f"{'passed' if report['basic_checks_passed'] else 'not passed'}."
                ))
            processed += 1
            if dataset_id:
                break

        if processed == 0:
            self.stdout.write("No pending direct-upload datasets were available.")
        else:
            self.stdout.write(f"Validation worker finished after {processed} dataset(s).")
        if failures:
            self.stderr.write(self.style.WARNING(
                f"{failures} dataset(s) need attention; no research approval was granted."
            ))

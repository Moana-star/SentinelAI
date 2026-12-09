"""Run a bounded research audit against a validated private dataset."""
from __future__ import annotations

import tempfile
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone

from api.management.commands.validate_pending_datasets import _download_private_blob
from api.models import AuditEvent, DatasetRecord
from api.research_audit import audit_research_csv

 
def validated_datasets_requiring_audit():
    """Include datasets with no audit key; SQL NOT on a missing JSON key is NULL."""
    return (
        DatasetRecord.objects.filter(
            status=DatasetRecord.Status.VALIDATED,
            source_file__startswith="sentinelai/pending/",
        )
        .filter(
            Q(validation_report__research_audit__isnull=True)
            | ~Q(validation_report__research_audit__state="completed")
            | Q(validation_report__research_audit__audit_version__lt=2)
        )
        .order_by("created_at")
    )


class Command(BaseCommand):
    help = "Audit validated private CSV datasets for duplicate rows and feature risks."

    def add_arguments(self, parser):
        parser.add_argument("--dataset-id", help="Audit one validated dataset UUID.")
        parser.add_argument("--max-datasets", type=int, default=1)

    def handle(self, *args, **options):
        maximum = options["max_datasets"]
        if not 1 <= maximum <= 20:
            raise CommandError("--max-datasets must be between 1 and 20.")
        query = validated_datasets_requiring_audit()
        if options["dataset_id"]:
            query = query.filter(pk=options["dataset_id"])
        datasets = list(query[:maximum])
        if not datasets:
            self.stdout.write("No validated datasets require a research audit.")
            return

        for dataset in datasets:
            report = dict(dataset.validation_report or {})
            size = int(report.get("file_size_bytes") or 0)
            if size <= 0:
                raise CommandError(f"Dataset {dataset.pk} has no registered private file size.")
            with tempfile.TemporaryDirectory(prefix="sentinelai-research-audit-") as directory:
                path = Path(directory) / "dataset.csv"
                actual_size = _download_private_blob(dataset.source_file.name, path)
                if actual_size != size:
                    raise CommandError(f"Dataset {dataset.pk} private file size verification failed.")
                audit = audit_research_csv(path, target_column=dataset.target_column)

            report["research_audit"] = audit
            report["research_audit"]["completed_at"] = timezone.now().isoformat()
            dataset.validation_report = report
            dataset.save(update_fields=["validation_report", "updated_at"])
            AuditEvent.objects.create(
                actor=dataset.created_by,
                action=AuditEvent.Action.UPDATE,
                entity_type="DatasetRecord",
                entity_id=str(dataset.pk),
                summary=f"Completed dataset research audit: {dataset.name}",
                metadata={
                    "audit_version": audit["audit_version"],
                    "rows_examined": audit["rows_examined"],
                    "duplicate_rows": audit["exact_duplicate_rows_after_first_occurrence"],
                    "human_review_required": True,
                },
            )
            self.stdout.write(self.style.SUCCESS(
                f"Audited {dataset.pk}: {audit['rows_examined']} rows; "
                f"{audit['exact_duplicate_rows_after_first_occurrence']} exact duplicate rows; "
                "human review remains required."
            ))

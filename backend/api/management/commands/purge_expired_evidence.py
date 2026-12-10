from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import AuditEvent, EvidenceAttachment


class Command(BaseCommand):
    help = "List expired private evidence; permanently purge only with --execute."

    def add_arguments(self, parser):
        parser.add_argument("--execute", action="store_true", help="Permanently remove expired evidence files.")
        parser.add_argument("--limit", type=int, default=500)

    def handle(self, *args, **options):
        limit = max(1, min(options["limit"], 5000))
        queryset = EvidenceAttachment.objects.filter(
            retention_until__lte=timezone.localdate(),
            legal_hold=False,
            purged_at__isnull=True,
        ).order_by("retention_until", "created_at")[:limit]
        records = list(queryset)
        if not options["execute"]:
            for item in records:
                self.stdout.write(
                    f"DRY RUN {item.pk} case={item.case_id} file={item.file_name} "
                    f"retention_until={item.retention_until}"
                )
            self.stdout.write(
                self.style.WARNING(
                    f"{len(records)} expired file(s) eligible. No files changed; pass --execute to purge."
                )
            )
            return

        for item in records:
            original_name = item.file_name
            original_hash = item.sha256
            original_size = item.file_size
            case_id = str(item.case_id)
            if item.file:
                item.file.delete(save=False)
            item.purged_at = timezone.now()
            item.save(update_fields=["file", "purged_at"])
            AuditEvent.objects.create(
                actor=None,
                action=AuditEvent.Action.UPDATE,
                entity_type="EvidenceAttachment",
                entity_id=str(item.pk),
                summary=f"Expired evidence file purged: {original_name}"[:255],
                metadata={
                    "case_id": case_id,
                    "file_name": original_name,
                    "sha256": original_hash,
                    "file_size": original_size,
                    "retention_until": item.retention_until.isoformat(),
                    "purged_at": item.purged_at.isoformat(),
                },
            )
            self.stdout.write(f"PURGED {item.pk} ({original_name})")
        self.stdout.write(self.style.SUCCESS(f"Purged {len(records)} expired evidence file(s)."))

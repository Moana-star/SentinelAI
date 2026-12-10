from django.core.management.base import BaseCommand
from django.utils import timezone

from api.evidence_scanning import scan_evidence_file
from api.models import EvidenceAttachment


class Command(BaseCommand):
    help = "Retry ClamAV scans for private case evidence awaiting or failing a scan."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        limit = max(1, min(options["limit"], 1000))
        queryset = EvidenceAttachment.objects.filter(
            scan_status__in=[
                EvidenceAttachment.ScanStatus.PENDING,
                EvidenceAttachment.ScanStatus.ERROR,
            ]
        ).order_by("created_at")[:limit]
        processed = 0
        for attachment in queryset:
            try:
                attachment.file.open("rb")
                result, engine, detail = scan_evidence_file(attachment.file)
            except Exception:
                result, engine, detail = (
                    EvidenceAttachment.ScanStatus.ERROR,
                    "",
                    "Evidence scan could not be completed.",
                )
            finally:
                try:
                    attachment.file.close()
                except Exception:
                    pass
            attachment.scan_status = result
            attachment.scan_engine = engine
            attachment.scan_detail = detail[:255]
            attachment.scanned_at = timezone.now() if result in {
                EvidenceAttachment.ScanStatus.CLEAN,
                EvidenceAttachment.ScanStatus.INFECTED,
                EvidenceAttachment.ScanStatus.ERROR,
            } else None
            attachment.save(update_fields=["scan_status", "scan_engine", "scan_detail", "scanned_at"])
            processed += 1
            self.stdout.write(f"{attachment.pk}: {result}")
        self.stdout.write(self.style.SUCCESS(f"Processed {processed} evidence file(s)."))

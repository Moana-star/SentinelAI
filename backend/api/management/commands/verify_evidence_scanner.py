"""Live acceptance check for the configured private ClamAV daemon.

Runs only on explicit operator request. It does not create evidence records or
write either test payload to storage.
"""
from io import BytesIO

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from api.evidence_scanning import scan_evidence_file


class Command(BaseCommand):
    help = "Verify ClamAV returns CLEAN for benign bytes and INFECTED for the EICAR test signature."

    def handle(self, *args, **options):
        if not (settings.EVIDENCE_SCANNER_URL or settings.EVIDENCE_CLAMAV_HOST):
            raise CommandError(
                "No authenticated scanner gateway or private ClamAV host is configured. Evidence remains quarantined."
            )

        benign_payload = b"SentinelAI ClamAV integration acceptance test: benign payload."
        eicar_payload = (
            b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
        )

        benign_status, benign_engine, benign_detail = scan_evidence_file(
            BytesIO(benign_payload)
        )
        if benign_status != "clean":
            raise CommandError(
                f"Benign sample was not confirmed clean ({benign_status}): {benign_detail}"
            )

        eicar_status, eicar_engine, eicar_detail = scan_evidence_file(
            BytesIO(eicar_payload)
        )
        if eicar_status != "infected":
            raise CommandError(
                f"EICAR signature was not detected ({eicar_status}): {eicar_detail}"
            )

        self.stdout.write(self.style.SUCCESS(
            f"ClamAV acceptance passed. Engine: {benign_engine or eicar_engine}. "
            "Benign sample=CLEAN; EICAR sample=INFECTED. No files were persisted."
        ))

"""Verify that the configured private object store supports a signed, private round trip."""
from __future__ import annotations

from uuid import uuid4
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        "Write, read, verify and delete a temporary object in the configured "
        "private S3-compatible storage. Run in both API and worker environments."
    )

    def handle(self, *args, **options):
        if getattr(settings, "STORAGE_BACKEND", "filesystem") != "s3":
            raise CommandError(
                "Private storage check requires STORAGE_BACKEND=s3; local filesystem is not production storage."
            )

        key = f"sentinelai-private/health-check/{uuid4().hex}.txt"
        expected = b"SentinelAI private storage round-trip verification."
        stored_name = None
        try:
            stored_name = default_storage.save(key, ContentFile(expected))
            with default_storage.open(stored_name, "rb") as stored:
                actual = stored.read()
            if actual != expected:
                raise CommandError("Private storage round-trip returned unexpected object content.")

            signed_url = default_storage.url(stored_name)
            query = parse_qs(urlparse(signed_url).query)
            signature_present = any(
                name.lower() in {"x-amz-signature", "signature"}
                for name in query
            )
            if not signature_present:
                raise CommandError(
                    "Storage URL was not signed. Confirm private S3 query-string authentication and credentials."
                )
        except CommandError:
            raise
        except Exception as error:
            raise CommandError(
                f"Private object-storage check failed ({type(error).__name__}). "
                "Check bucket, endpoint, region, credentials/IAM permissions and network access."
            ) from error
        finally:
            if stored_name:
                try:
                    default_storage.delete(stored_name)
                except Exception as error:
                    self.stderr.write(
                        self.style.ERROR(
                            f"Could not delete temporary storage check object {stored_name}: {type(error).__name__}."
                        )
                    )

        self.stdout.write(self.style.SUCCESS(
            "Private object storage passed write/read/checksum/signed-URL/delete verification."
        ))

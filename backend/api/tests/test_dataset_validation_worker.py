from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from api.management.commands import validate_pending_datasets as worker
from api.models import AuditEvent, DatasetRecord


class PrivateBlobStreamingTests(SimpleTestCase):
    def test_download_streams_chunks_to_disk(self):
        class FakeResponse:
            status_code = 200

            @property
            def stream(self):
                async def chunks():
                    yield b"first,"
                    yield b"second"
                return chunks()

        class FakeClient:
            async def get(self, pathname, *, access):
                self.pathname = pathname
                self.access = access
                return FakeResponse()

        fake_client = FakeClient()
        with TemporaryDirectory() as directory:
            destination = Path(directory) / "dataset.csv"
            with patch("vercel.blob.AsyncBlobClient", return_value=fake_client):
                written = worker._download_private_blob(
                    "sentinelai/pending/42/example.csv", destination
                )

            self.assertEqual(written, len(b"first,second"))
            self.assertEqual(destination.read_bytes(), b"first,second")
            self.assertEqual(fake_client.access, "private")

    def test_download_rejects_missing_blob(self):
        class FakeClient:
            async def get(self, pathname, *, access):
                return None

        with TemporaryDirectory() as directory:
            with patch("vercel.blob.AsyncBlobClient", return_value=FakeClient()):
                with self.assertRaises(RuntimeError):
                    worker._download_private_blob(
                        "sentinelai/pending/42/missing.csv",
                        Path(directory) / "missing.csv",
                    )

    def test_download_stops_when_configured_limit_is_exceeded(self):
        class FakeResponse:
            status_code = 200

            @property
            def stream(self):
                async def chunks():
                    yield b"12345"
                return chunks()

        class FakeClient:
            async def get(self, pathname, *, access):
                return FakeResponse()

        with TemporaryDirectory() as directory:
            with patch.object(worker.settings, "MAX_DATASET_FILE_BYTES", 4):
                with patch("vercel.blob.AsyncBlobClient", return_value=FakeClient()):
                    with self.assertRaises(ValueError):
                        worker._download_private_blob(
                            "sentinelai/pending/42/large.csv",
                            Path(directory) / "large.csv",
                        )


class PendingDatasetWorkerCommandTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="worker-test", password="not-a-real-password"
        )
        self.dataset = DatasetRecord.objects.create(
            name="Worker fixture",
            source="Test fixture",
            file_name="fixture.csv",
            target_column="label",
            created_by=self.user,
            status=DatasetRecord.Status.PENDING,
            validation_report={
                "validation_state": "pending",
                "storage": "private_vercel_blob",
                "file_size_bytes": 32,
            },
        )
        self.dataset.source_file.name = (
            f"sentinelai/pending/{self.user.pk}/fixture.csv"
        )
        self.dataset.save(update_fields=["source_file"])

    @patch(
        "api.management.commands.validate_pending_datasets._validate_dataset"
    )
    def test_basic_pass_moves_dataset_to_validated_not_approved(self, validate):
        validate.return_value = {
            "sha256": "a" * 64,
            "row_count": 12,
            "feature_count": 4,
            "target_column": "label",
            "basic_checks_passed": True,
        }

        call_command("validate_pending_datasets", max_datasets=1, verbosity=0)

        self.dataset.refresh_from_db()
        self.assertEqual(self.dataset.status, DatasetRecord.Status.VALIDATED)
        self.assertEqual(self.dataset.sha256, "a" * 64)
        self.assertEqual(self.dataset.row_count, 12)
        self.assertEqual(
            self.dataset.validation_report["validation_state"], "completed"
        )
        self.assertTrue(
            AuditEvent.objects.filter(
                entity_type="DatasetRecord",
                entity_id=str(self.dataset.pk),
                action=AuditEvent.Action.STATUS_CHANGE,
            ).exists()
        )

    @patch(
        "api.management.commands.validate_pending_datasets._validate_dataset"
    )
    def test_csv_validation_error_does_not_approve_dataset(self, validate):
        validate.side_effect = worker.DatasetUploadError("Missing target labels")

        call_command("validate_pending_datasets", max_datasets=1, verbosity=0)

        self.dataset.refresh_from_db()
        self.assertEqual(self.dataset.status, DatasetRecord.Status.PENDING)
        self.assertEqual(
            self.dataset.validation_report["validation_state"], "completed"
        )
        self.assertFalse(self.dataset.validation_report["basic_checks_passed"])
        self.assertEqual(self.dataset.validation_report["message"], "Missing target labels")

    @patch(
        "api.management.commands.validate_pending_datasets._validate_dataset"
    )
    def test_storage_failure_is_recorded_as_retryable(self, validate):
        validate.side_effect = RuntimeError("private storage unavailable")

        call_command("validate_pending_datasets", max_datasets=1, verbosity=0)

        self.dataset.refresh_from_db()
        self.assertEqual(self.dataset.status, DatasetRecord.Status.PENDING)
        self.assertEqual(self.dataset.validation_report["validation_state"], "failed")
        self.assertEqual(
            self.dataset.validation_report["error_type"], "RuntimeError"
        )

    def test_command_rejects_unbounded_batch_size(self):
        with self.assertRaises(Exception):
            call_command("validate_pending_datasets", max_datasets=101, verbosity=0)

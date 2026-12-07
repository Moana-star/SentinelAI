from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from api.dataset_validation import DatasetUploadError
from api.management.commands import validate_pending_datasets as worker
from api.models import AuditEvent, DatasetRecord


class UploadedCsvDuplicateHeaderTests(SimpleTestCase):
    def test_repeated_headers_are_canonicalised_and_flagged(self):
        uploaded = SimpleUploadedFile(
            "flows.csv",
            b"duration,duration,Label\\n1,10,BENIGN\\n2,20,DDoS\\n",
            content_type="text/csv",
        )
        report = __import__(
            "api.dataset_validation", fromlist=["inspect_uploaded_csv"]
        ).inspect_uploaded_csv(uploaded, target_column="Label")

        self.assertEqual(report["columns"], ["duration", "duration.1", "Label"])
        self.assertEqual(report["duplicate_source_headers"], ["duration"])
        self.assertTrue(report["basic_checks_passed"])
        self.assertTrue(any(
            finding["category"] == "duplicate_source_column"
            for finding in report["feature_schema_audit"]["findings"]
        ))


class PrivateBlobStreamingTests(SimpleTestCase):
    def _stream_context(self, chunks, status_code=200):
        class FakeDownload:
            class Metadata:
                pass

            def __init__(self):
                self.metadata = self.Metadata()
                self.metadata.status_code = status_code

            def __aiter__(self):
                async def iterator():
                    for chunk in chunks:
                        yield chunk
                return iterator()

        class Context:
            async def __aenter__(self):
                return FakeDownload()

            async def __aexit__(self, exc_type, exc, traceback):
                return False

        return Context()

    def test_download_streams_private_blob_chunks_to_disk(self):
        with TemporaryDirectory() as directory:
            destination = Path(directory) / "dataset.csv"
            with patch(
                "vercel.blob.stream_blob",
                return_value=self._stream_context([b"first,", b"second"]),
            ) as stream_blob:
                written = worker._download_private_blob(
                    "sentinelai/pending/42/example.csv", destination
                )

            self.assertEqual(written, len(b"first,second"))
            self.assertEqual(destination.read_bytes(), b"first,second")
            stream_blob.assert_called_once_with(
                "sentinelai/pending/42/example.csv", access="private"
            )

    def test_download_rejects_non_success_blob_response(self):
        with TemporaryDirectory() as directory:
            with patch(
                "vercel.blob.stream_blob",
                return_value=self._stream_context([], status_code=403),
            ):
                with self.assertRaises(RuntimeError):
                    worker._download_private_blob(
                        "sentinelai/pending/42/forbidden.csv",
                        Path(directory) / "forbidden.csv",
                    )

    def test_download_stops_when_configured_limit_is_exceeded(self):
        with TemporaryDirectory() as directory:
            with patch.object(worker.settings, "MAX_DATASET_FILE_BYTES", 4):
                with patch(
                    "vercel.blob.stream_blob",
                    return_value=self._stream_context([b"12345"]),
                ):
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
        validate.side_effect = DatasetUploadError("Missing target labels")

        call_command("validate_pending_datasets", max_datasets=1, verbosity=0)

        self.dataset.refresh_from_db()
        self.assertEqual(self.dataset.status, DatasetRecord.Status.PENDING)
        self.assertEqual(
            self.dataset.validation_report["validation_state"], "completed"
        )
        self.assertFalse(self.dataset.validation_report["basic_checks_passed"])
        self.assertEqual(
            self.dataset.validation_report["message"], "Missing target labels"
        )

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

    def test_validation_runs_real_csv_inspector_after_stream_download(self):
        csv_bytes = b"duration,protocol,label\n1,tcp,BENIGN\n2,udp,ATTACK\n"
        self.dataset.validation_report["file_size_bytes"] = len(csv_bytes)
        self.dataset.save(update_fields=["validation_report"])

        def write_fixture(pathname, destination):
            destination.write_bytes(csv_bytes)
            return len(csv_bytes)

        with patch(
            "api.management.commands.validate_pending_datasets._download_private_blob",
            side_effect=write_fixture,
        ):
            report = worker._validate_dataset(self.dataset)

        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["feature_count"], 2)
        self.assertEqual(report["target_column"], "label")
        self.assertEqual(report["sha256"], sha256(csv_bytes).hexdigest())
        self.assertTrue(report["basic_checks_passed"])

    def test_stale_processing_claim_can_be_recovered(self):
        old_started = (timezone.now() - timedelta(hours=1)).isoformat()
        self.dataset.validation_report = {
            "validation_state": "processing",
            "validation_started_at": old_started,
            "file_size_bytes": 32,
        }
        self.dataset.save(update_fields=["validation_report"])

        claimed = worker._claim_dataset(stale_before=timezone.now().isoformat())

        self.assertEqual(claimed.pk, self.dataset.pk)
        self.assertEqual(
            claimed.validation_report["validation_state"], "processing"
        )
        self.assertNotEqual(
            claimed.validation_report["validation_started_at"], old_started
        )

    def test_command_rejects_unbounded_batch_size(self):
        with self.assertRaises(CommandError):
            call_command("validate_pending_datasets", max_datasets=101, verbosity=0)

import hashlib
import json
import tempfile
from unittest.mock import patch

import numpy as np
import pandas as pd
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from rest_framework.test import APIClient

from .admin import DatasetRecordAdmin
from .detection_worker import process_detection_run
from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation


User = get_user_model()


class CompleteResearchWorkflowTests(TestCase):
    """Exercise upload -> admin approval -> queued run -> worker -> review -> audit."""

    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.analyst = User.objects.create_user(
            username="e2e-analyst", password="test-password-123"
        )
        analyst_group, _ = Group.objects.get_or_create(name="Security Analyst")
        self.analyst.groups.add(analyst_group)

        self.admin_user = User.objects.create_superuser(
            username="e2e-admin",
            email="e2e-admin@example.test",
            password="test-password-123",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.analyst)

    def synthetic_csv(self):
        rng = np.random.default_rng(20261208)
        benign_count, attack_count = 180, 120
        total = benign_count + attack_count
        frame = pd.DataFrame({
            "Flow Duration": np.r_[
                rng.normal(10, 1, benign_count),
                rng.normal(100, 4, attack_count),
            ],
            "Packet Count": np.r_[
                rng.normal(3, 0.5, benign_count),
                rng.normal(30, 2, attack_count),
            ],
            "Protocol": ["tcp", "udp", "tcp"] * (total // 3),
            "Flow ID": [f"synthetic-flow-{index}" for index in range(total)],
            "Label": np.array(["BENIGN"] * benign_count + ["DoS"] * attack_count),
        })
        return frame.to_csv(index=False).encode("utf-8")

    def test_complete_synthetic_research_workflow(self):
        csv_bytes = self.synthetic_csv()
        upload = SimpleUploadedFile(
            "sentinelai-e2e-synthetic.csv",
            csv_bytes,
            content_type="text/csv",
        )
        upload_response = self.client.post(
            "/api/datasets/upload/",
            {
                "file": upload,
                "name": "SentinelAI E2E synthetic fixture",
                "source": "Synthetic",
                "target_column": "Label",
            },
            format="multipart",
        )
        self.assertEqual(upload_response.status_code, 201, upload_response.data)

        dataset = DatasetRecord.objects.get(pk=upload_response.data["id"])
        self.assertEqual(dataset.status, DatasetRecord.Status.VALIDATED)
        self.assertEqual(dataset.row_count, 300)
        self.assertEqual(dataset.sha256, hashlib.sha256(csv_bytes).hexdigest())
        self.assertTrue(dataset.source_file.storage.exists(dataset.source_file.name))

        # Approval is performed through the same admin validation gate as production.
        dataset.notes = (
            "Synthetic-only test. Flow ID is excluded as a unique identifier; "
            "no live traffic or personal data is represented."
        )
        dataset.status = DatasetRecord.Status.APPROVED
        request = RequestFactory().post("/admin/api/datasetrecord/")
        request.user = self.admin_user
        DatasetRecordAdmin(DatasetRecord, admin.site).save_model(
            request, dataset, form=None, change=True
        )
        dataset.refresh_from_db()
        self.assertEqual(dataset.status, DatasetRecord.Status.APPROVED)
        self.assertTrue(
            AuditEvent.objects.filter(
                entity_type="DatasetRecord",
                entity_id=str(dataset.pk),
                action=AuditEvent.Action.STATUS_CHANGE,
            ).exists()
        )

        configuration = {
            "benign_label": "BENIGN",
            "feature_decisions": {
                "Flow ID": {
                    "decision": "exclude",
                    "reason": "Synthetic unique identifier; not a behavioural feature.",
                }
            },
            "provenance": {
                "dataset_version": "synthetic-e2e-v1",
                "source_url": "https://example.org/sentinelai-synthetic-e2e",
                "licence": "Synthetic fixture created for automated software testing.",
                "download_date": "2026-12-08",
            },
            "random_state": 19,
            "n_estimators": 10,
            "max_benign_fpr": 0.01,
        }
        queue_response = self.client.post(
            "/api/runs/",
            {
                "dataset": str(dataset.pk),
                "model_version": "sentinelai-baseline-v1",
                "configuration": configuration,
            },
            format="json",
        )
        self.assertEqual(queue_response.status_code, 201, queue_response.data)
        run = DetectionRun.objects.get(pk=queue_response.data["id"])
        self.assertEqual(run.status, DetectionRun.Status.QUEUED)

        def synthetic_explanations(pipeline, background, samples, **kwargs):
            targets = kwargs["target_classes"]
            return {
                "method": "SyntheticSHAPExplainer",
                "explained_records": len(samples),
                "global_top_features": [
                    {"feature": "numeric__Flow Duration", "mean_absolute_shap": 0.8}
                ],
                "records": [
                    {
                        "method": "SyntheticSHAPExplainer",
                        "explained_class": target,
                        "top_features": [
                            {"feature": "numeric__Flow Duration", "shap_value": 0.8}
                        ],
                    }
                    for target in targets
                ],
            }

        with patch(
            "api.detection_worker.explain_pipeline_predictions",
            side_effect=synthetic_explanations,
        ):
            process_detection_run(run)

        run.refresh_from_db()
        self.assertEqual(run.status, DetectionRun.Status.COMPLETED)
        self.assertTrue(run.artifact_file.name)
        self.assertTrue(run.artifact_file.storage.exists(run.artifact_file.name))
        self.assertEqual(run.summary["worker"]["state"], "completed")
        self.assertGreater(Alert.objects.filter(detection_run=run).count(), 0)

        alert = Alert.objects.filter(detection_run=run).first()
        self.assertIn("shap", alert.explanation)
        self.assertFalse(alert.explanation["score"]["calibrated"])

        review_response = self.client.patch(
            f"/api/alerts/{alert.pk}/",
            {"status": "investigating"},
            format="json",
        )
        self.assertEqual(review_response.status_code, 200, review_response.data)
        alert.refresh_from_db()
        self.assertEqual(alert.status, Alert.Status.INVESTIGATING)

        investigation_response = self.client.post(
            "/api/investigations/",
            {
                "alert": str(alert.pk),
                "notes": "Synthetic E2E review: inspect the explained held-out record.",
            },
            format="json",
        )
        self.assertEqual(investigation_response.status_code, 201, investigation_response.data)
        self.assertTrue(
            Investigation.objects.filter(alert=alert).exists()
        )

        self.assertTrue(
            AuditEvent.objects.filter(
                entity_type="DetectionRunResult",
                entity_id=str(run.pk),
            ).exists()
        )
        self.assertTrue(
            AuditEvent.objects.filter(
                entity_type="Alert",
                entity_id=str(alert.pk),
                action=AuditEvent.Action.STATUS_CHANGE,
            ).exists()
        )

    @patch("api.views.blob_storage.head_blob")
    def test_finalize_private_upload_accepts_long_account_scoped_blob_path(self, head_blob):
        from types import SimpleNamespace

        head_blob.return_value = SimpleNamespace(size=1024)
        pathname = (
            f"sentinelai/pending/{self.analyst.pk}/"
            + ("long-private-upload-path-" * 5)
            + "dataset.csv"
        )
        self.assertGreater(len(pathname), 100)

        response = self.client.post(
            "/api/datasets/finalize-client-upload/",
            {
                "pathname": pathname,
                "file_name": "cicids2017-ddos.csv",
                "name": "CICIDS2017 long-path regression test",
                "source": "CICIDS2017",
                "target_column": "Label",
                "notes": "Automated regression test for account-scoped private Blob paths.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        dataset = DatasetRecord.objects.get(pk=response.data["id"])
        self.assertEqual(dataset.source_file.name, pathname)
        self.assertEqual(dataset.created_by_id, self.analyst.pk)
        self.assertEqual(dataset.status, DatasetRecord.Status.PENDING)


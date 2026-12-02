import hashlib
import json
import tempfile
from unittest.mock import patch

import numpy as np
import pandas as pd
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from .models import Alert, AuditEvent, DatasetRecord, DetectionRun
from .detection_worker import process_detection_run


User = get_user_model()


class DetectionWorkerTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.user = User.objects.create_user(
            username="worker-analyst", password="test-password-123"
        )
        rng = np.random.default_rng(2026)
        benign_count = 180
        attack_count = 120
        total = benign_count + attack_count
        labels = np.array(["BENIGN"] * benign_count + ["DoS"] * attack_count)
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
            "Flow ID": [f"fixture-{index}" for index in range(total)],
            "Label": labels,
        })
        self.csv_bytes = frame.to_csv(index=False).encode("utf-8")
        self.dataset = DatasetRecord.objects.create(
            name="Synthetic worker fixture",
            source="Synthetic",
            file_name="worker-fixture.csv",
            source_file=SimpleUploadedFile(
                "worker-fixture.csv", self.csv_bytes, content_type="text/csv"
            ),
            sha256=hashlib.sha256(self.csv_bytes).hexdigest(),
            row_count=total,
            feature_count=4,
            target_column="Label",
            status=DatasetRecord.Status.APPROVED,
            created_by=self.user,
        )
        self.run = DetectionRun.objects.create(
            dataset=self.dataset,
            model_version="sentinelai-baseline-v1",
            configuration={
                "benign_label": "BENIGN",
                "feature_decisions": {
                    "Flow ID": {
                        "decision": "exclude",
                        "reason": "Synthetic unique identifier excluded from model features.",
                    }
                },
                "provenance": {
                    "dataset_version": "synthetic-test-v1",
                    "source_url": "https://example.org/synthetic",
                    "licence": "Synthetic test fixture",
                    "download_date": "2026-12-02",
                },
                "random_state": 19,
                "n_estimators": 10,
                "max_benign_fpr": 0.01,
            },
            created_by=self.user,
        )

    def tearDown(self):
        if self.dataset.source_file:
            self.dataset.source_file.delete(save=False)
        super().tearDown()

    @patch("api.detection_worker.explain_pipeline_predictions")
    def test_worker_trains_saves_model_and_creates_explained_test_alerts(self, explain):
        def fake_explanations(pipeline, background, samples, **kwargs):
            target_classes = kwargs["target_classes"]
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
                    for target in target_classes
                ],
            }

        explain.side_effect = fake_explanations

        result = process_detection_run(self.run)

        self.run.refresh_from_db()
        self.assertEqual(result["status"], DetectionRun.Status.COMPLETED)
        self.assertEqual(self.run.status, DetectionRun.Status.COMPLETED)
        self.assertEqual(self.run.rows_processed, 45)
        self.assertTrue(self.run.artifact_file.name)
        self.assertTrue(self.run.artifact_file.storage.exists(self.run.artifact_file.name))
        self.assertEqual(self.run.summary["experiment"]["inference"]["explanation_method"], "SyntheticSHAPExplainer")
        self.assertEqual(self.run.summary["artifact"]["serialization"], "joblib; load only trusted model artifacts")
        self.assertGreater(Alert.objects.filter(detection_run=self.run).count(), 0)
        alert = Alert.objects.filter(detection_run=self.run).first()
        self.assertEqual(alert.explanation["explanation_type"], "SHAP model-behaviour attribution")
        self.assertEqual(alert.explanation["shap"]["method"], "SyntheticSHAPExplainer")
        self.assertFalse(alert.explanation["score"]["calibrated"])
        self.assertTrue(
            AuditEvent.objects.filter(
                entity_type="DetectionRunResult", entity_id=str(self.run.pk)
            ).exists()
        )

    def test_worker_refuses_a_dataset_whose_checksum_has_changed(self):
        self.dataset.sha256 = "0" * 64
        self.dataset.save(update_fields=["sha256"])
        with self.assertRaisesRegex(ValueError, "checksum"):
            process_detection_run(self.run)

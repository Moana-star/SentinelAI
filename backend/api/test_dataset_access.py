import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from .models import DatasetRecord


User = get_user_model()


class PrivateDatasetDownloadTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.storage_settings = {
            "default": {
                "BACKEND": "django.core.files.storage.FileSystemStorage",
                "OPTIONS": {"location": self.temp_dir.name},
            },
            "staticfiles": {
                "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
            },
        }
        self.analyst_group, _ = Group.objects.get_or_create(name="Security Analyst")
        self.evaluator_group, _ = Group.objects.get_or_create(name="Research Evaluator")
        self.analyst = User.objects.create_user("dataset-analyst", password="test-password-123")
        self.analyst.groups.add(self.analyst_group)
        self.evaluator = User.objects.create_user("dataset-evaluator", password="test-password-123")
        self.evaluator.groups.add(self.evaluator_group)
        self.dataset = DatasetRecord.objects.create(
            name="Private fixture",
            source="test",
            file_name="flows.csv",
            created_by=self.analyst,
        )
        with override_settings(STORAGES=self.storage_settings):
            self.dataset.source_file.save(
                "flows.csv",
                ContentFile(b"duration,Label\n10,BENIGN\n20,ATTACK\n"),
                save=True,
            )

    def test_analyst_can_download_original_csv_without_public_cache(self):
        client = APIClient()
        client.force_authenticate(user=self.analyst)

        with override_settings(STORAGES=self.storage_settings):
            response = client.get(reverse("dataset-download", args=[self.dataset.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), b"duration,Label\n10,BENIGN\n20,ATTACK\n")

        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_research_evaluator_cannot_download_dataset(self):
        client = APIClient()
        client.force_authenticate(user=self.evaluator)

        response = client.get(reverse("dataset-download", args=[self.dataset.pk]))

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_cannot_download_dataset(self):
        response = APIClient().get(reverse("dataset-download", args=[self.dataset.pk]))

        self.assertEqual(response.status_code, 403)

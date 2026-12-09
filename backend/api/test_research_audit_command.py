from django.contrib.auth import get_user_model
from django.test import TestCase

from api.management.commands.audit_validated_datasets import validated_datasets_requiring_audit
from api.models import DatasetRecord


class ValidatedDatasetAuditSelectionTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="research-audit-test",
            password="test-only-password",
        )

    def create_dataset(self, name, validation_report):
        return DatasetRecord.objects.create(
            name=name,
            source="CICIDS2017",
            file_name=f"{name}.csv",
            source_file=f"sentinelai/pending/1/{name}.csv",
            target_column="Label",
            status=DatasetRecord.Status.VALIDATED,
            validation_report=validation_report,
            created_by=self.user,
        )

    def test_includes_validated_dataset_without_research_audit_key(self):
        dataset = self.create_dataset("needs-audit", {"basic_checks_passed": True})

        selected_ids = set(
            validated_datasets_requiring_audit().values_list("pk", flat=True)
        )

        self.assertIn(dataset.pk, selected_ids)

    def test_reaudits_completed_older_audit_versions(self):
        dataset = self.create_dataset(
            "older-audit",
            {"research_audit": {"state": "completed", "audit_version": 1}},
        )

        selected_ids = set(
            validated_datasets_requiring_audit().values_list("pk", flat=True)
        )

        self.assertIn(dataset.pk, selected_ids)

    def test_excludes_dataset_with_completed_current_audit(self):
        dataset = self.create_dataset(
            "current-audit",
            {"research_audit": {"state": "completed", "audit_version": 2}},
        )

        selected_ids = set(
            validated_datasets_requiring_audit().values_list("pk", flat=True)
        )

        self.assertNotIn(dataset.pk, selected_ids)

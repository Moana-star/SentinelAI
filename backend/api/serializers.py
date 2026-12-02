from rest_framework import serializers

from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation


class DatasetRecordSerializer(serializers.ModelSerializer):
    created_by = serializers.ReadOnlyField(source="created_by.username")
    source_file = serializers.CharField(source="source_file.name", read_only=True)

    class Meta:
        model = DatasetRecord
        fields = "__all__"
        read_only_fields = ("id", "created_by", "created_at", "updated_at", "status", "file_name", "sha256", "row_count", "feature_count", "target_column", "source_file", "validation_report")


class DetectionRunSerializer(serializers.ModelSerializer):
    created_by = serializers.ReadOnlyField(source="created_by.username")

    def validate_dataset(self, dataset):
        if dataset.status != DatasetRecord.Status.APPROVED:
            raise serializers.ValidationError(
                "The dataset must pass basic CSV checks and receive research approval before a run can be queued."
            )
        return dataset

    class Meta:
        model = DetectionRun
        fields = "__all__"
        read_only_fields = (
            "id", "created_by", "created_at", "updated_at", "status",
            "started_at", "completed_at", "rows_processed", "summary",
        )


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at")


class InvestigationSerializer(serializers.ModelSerializer):
    assigned_to_username = serializers.ReadOnlyField(source="assigned_to.username")

    class Meta:
        model = Investigation
        fields = "__all__"
        read_only_fields = ("id", "assigned_to_username", "created_at", "updated_at")


class AuditEventSerializer(serializers.ModelSerializer):
    actor_username = serializers.ReadOnlyField(source="actor.username")

    class Meta:
        model = AuditEvent
        fields = (
            "id", "actor", "actor_username", "action", "entity_type",
            "entity_id", "summary", "metadata", "created_at",
        )
        read_only_fields = fields

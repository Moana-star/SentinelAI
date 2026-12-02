from rest_framework import serializers

from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation


class DatasetRecordSerializer(serializers.ModelSerializer):
    created_by = serializers.ReadOnlyField(source="created_by.username")
    source_file = serializers.CharField(source="source_file.name", read_only=True)

    def validate_sha256(self, value):
        value = value.strip().lower()
        if value and (len(value) != 64 or any(char not in "0123456789abcdef" for char in value)):
            raise serializers.ValidationError("SHA-256 must contain exactly 64 hexadecimal characters.")
        return value

    def validate_file_name(self, value):
        if "/" in value or "\\" in value or value in {".", ".."}:
            raise serializers.ValidationError("Store a file name only, not a path.")
        return value

    class Meta:
        model = DatasetRecord
        fields = "__all__"
        read_only_fields = ("id", "created_by", "created_at", "updated_at", "status", "source_file", "validation_report")


class DetectionRunSerializer(serializers.ModelSerializer):
    created_by = serializers.ReadOnlyField(source="created_by.username")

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

from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation


class NoDeleteAdminMixin:
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DatasetRecord)
class DatasetRecordAdmin(NoDeleteAdminMixin, admin.ModelAdmin):
    list_display = ("name", "source", "status", "row_count", "created_by", "created_at")
    list_filter = ("source", "status", "created_at")
    search_fields = ("name", "file_name", "sha256")
    readonly_fields = ("created_at", "updated_at", "sha256", "row_count", "feature_count", "target_column", "source_file", "validation_report")

    def has_add_permission(self, request):
        return False

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = DatasetRecord.objects.get(pk=obj.pk).status
        if obj.status == DatasetRecord.Status.APPROVED:
            if not obj.source_file or not obj.validation_report.get("basic_checks_passed"):
                raise ValidationError(
                    "A dataset needs a stored CSV and passed structural/label checks before research approval."
                )
            if not obj.notes.strip():
                raise ValidationError(
                    "Add the human feature/leakage review rationale to the dataset notes before approval."
                )
        super().save_model(request, obj, form, change)
        if change and previous_status != obj.status:
            AuditEvent.objects.create(
                actor=request.user,
                action=AuditEvent.Action.STATUS_CHANGE,
                entity_type="DatasetRecord",
                entity_id=str(obj.pk),
                summary=f"Changed dataset review status: {obj.name}",
                metadata={"previous_status": previous_status, "status": obj.status},
            )


@admin.register(DetectionRun)
class DetectionRunAdmin(NoDeleteAdminMixin, admin.ModelAdmin):
    list_display = ("model_version", "dataset", "status", "rows_processed", "created_by")
    list_filter = ("status", "created_at")
    search_fields = ("model_version", "dataset__name")
    readonly_fields = (
        "created_at", "updated_at", "status", "rows_processed", "summary",
        "configuration", "artifact_file", "started_at", "completed_at",
    )

    def has_add_permission(self, request):
        return False


@admin.register(Alert)
class AlertAdmin(NoDeleteAdminMixin, admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    list_display = ("predicted_label", "severity", "status", "confidence", "created_at")
    list_filter = ("severity", "status", "created_at")
    search_fields = ("predicted_label", "detection_run__model_version")
    readonly_fields = (
        "id", "detection_run", "record_reference", "predicted_label",
        "severity", "confidence", "explanation", "created_at", "updated_at",
    )


@admin.register(Investigation)
class InvestigationAdmin(NoDeleteAdminMixin, admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    list_display = ("alert", "status", "outcome", "assigned_to", "updated_at")
    list_filter = ("status", "outcome")
    search_fields = ("alert__predicted_label", "notes")


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("action", "entity_type", "entity_id", "actor", "created_at")
    list_filter = ("action", "entity_type", "created_at")
    search_fields = ("summary", "entity_id", "actor__username")
    readonly_fields = ("id", "actor", "action", "entity_type", "entity_id", "summary", "metadata", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


from .models import NetworkSensor, LiveTelemetryEvent


@admin.register(NetworkSensor)
class NetworkSensorAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "active", "last_seen_at", "created_at")
    list_filter = ("active",)
    search_fields = ("name", "owner__username")
    readonly_fields = ("token_sha256", "created_at", "updated_at", "last_seen_at")


@admin.register(LiveTelemetryEvent)
class LiveTelemetryEventAdmin(admin.ModelAdmin):
    list_display = ("event_type", "sensor", "source_ip", "destination_ip", "protocol", "observed_at")
    list_filter = ("event_type", "protocol")
    search_fields = ("event_id", "source_ip", "destination_ip", "sensor__name")
    readonly_fields = ("id", "sensor", "event_id", "observed_at", "event_type", "source_ip", "destination_ip", "source_port", "destination_port", "protocol", "payload", "received_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

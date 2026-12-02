from django.contrib import admin

from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation


@admin.register(DatasetRecord)
class DatasetRecordAdmin(admin.ModelAdmin):
    list_display = ("name", "source", "status", "row_count", "created_by", "created_at")
    list_filter = ("source", "status", "created_at")
    search_fields = ("name", "file_name", "sha256")
    readonly_fields = ("created_at", "updated_at", "sha256", "row_count", "feature_count", "target_column", "source_file", "validation_report")

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = DatasetRecord.objects.get(pk=obj.pk).status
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
class DetectionRunAdmin(admin.ModelAdmin):
    list_display = ("model_version", "dataset", "status", "rows_processed", "created_by")
    list_filter = ("status", "created_at")
    search_fields = ("model_version", "dataset__name")


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("predicted_label", "severity", "status", "confidence", "created_at")
    list_filter = ("severity", "status", "created_at")
    search_fields = ("predicted_label", "detection_run__model_version")


@admin.register(Investigation)
class InvestigationAdmin(admin.ModelAdmin):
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

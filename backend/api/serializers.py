from datetime import date
from pathlib import Path
from django.conf import settings
from rest_framework import serializers

from .models import Alert, AuditEvent, CaseEvent, CrossDatasetEvaluation, DatasetRecord, DetectionRun, EvidenceAttachment, Investigation, InvestigationEvent, SecurityCase, UserNotification
from .workspace_models import ProjectMembership, WorkspaceMembership



def _can_access_project(user, project, write=False):
    if not user or not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
        return True
    if project.owner_id == user.pk:
        return True
    project_roles = [ProjectMembership.Role.MANAGER, ProjectMembership.Role.ANALYST, ProjectMembership.Role.RESEARCHER]
    if not write:
        project_roles.append(ProjectMembership.Role.VIEWER)
    if ProjectMembership.objects.filter(project=project, user=user, role__in=project_roles).exists():
        return True
    workspace_roles = [WorkspaceMembership.Role.OWNER, WorkspaceMembership.Role.ADMIN, WorkspaceMembership.Role.ANALYST, WorkspaceMembership.Role.RESEARCHER]
    if not write:
        workspace_roles.append(WorkspaceMembership.Role.VIEWER)
    return bool(project.workspace_id and WorkspaceMembership.objects.filter(
        workspace_id=project.workspace_id, user=user, role__in=workspace_roles
    ).exists())


class DatasetRecordSerializer(serializers.ModelSerializer):
    created_by = serializers.ReadOnlyField(source="created_by.username")
    source_file = serializers.CharField(source="source_file.name", read_only=True)

    def validate_project(self, project):
        request = self.context.get("request")
        if project and request and not _can_access_project(request.user, project, write=True):
            raise serializers.ValidationError("You need a project manager, analyst or researcher role to add datasets to this project.")
        return project

    def validate(self, attrs):
        request = self.context.get("request")
        project = attrs.get("project", self.instance.project if self.instance else None)
        if project and request and not _can_access_project(request.user, project, write=True):
            raise serializers.ValidationError({"project": "Only project managers, analysts or researchers can modify project datasets."})
        return attrs

    class Meta:
        model = DatasetRecord
        fields = "__all__"
        read_only_fields = ("id", "created_by", "created_at", "updated_at", "status", "file_name", "sha256", "row_count", "feature_count", "target_column", "source_file", "validation_report")


class DetectionRunSerializer(serializers.ModelSerializer):
    configuration = serializers.JSONField(required=True)
    created_by = serializers.ReadOnlyField(source="created_by.username")
    artifact_file = serializers.CharField(source="artifact_file.name", read_only=True)

    def validate_dataset(self, dataset):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        is_admin = bool(user and user.is_authenticated and (
            user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()
        ))
        if user and user.is_authenticated and not is_admin:
            if dataset.created_by_id != user.pk and not (
                dataset.project_id and _can_access_project(user, dataset.project, write=True)
            ):
                raise serializers.ValidationError("You can run experiments only on datasets you own or can access through a research project.")
        if dataset.status != DatasetRecord.Status.APPROVED:
            raise serializers.ValidationError(
                "The dataset must pass basic CSV checks and receive research approval before a run can be queued."
            )
        if not dataset.source_file:
            raise serializers.ValidationError("The approved dataset has no stored source CSV.")
        return dataset

    def validate_model_version(self, value):
        value = value.strip()
        if value != "sentinelai-baseline-v1":
            raise serializers.ValidationError(
                "Only the supported sentinelai-baseline-v1 experiment runner can be queued."
            )
        return value

    def validate_configuration(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Configuration must be a JSON object.")
        required = {"benign_label", "feature_decisions", "provenance"}
        missing = sorted(required - set(value))
        unexpected = sorted(set(value) - required - {
            "random_state", "n_estimators", "max_benign_fpr"
        })
        if missing or unexpected:
            messages = []
            if missing:
                messages.append("Missing: " + ", ".join(missing))
            if unexpected:
                messages.append("Unsupported: " + ", ".join(unexpected))
            raise serializers.ValidationError("; ".join(messages))

        benign_label = value.get("benign_label")
        if not isinstance(benign_label, str) or not benign_label.strip() or len(benign_label.strip()) > 100:
            raise serializers.ValidationError("benign_label must be a non-empty string of at most 100 characters.")

        decisions = value.get("feature_decisions")
        if not isinstance(decisions, dict):
            raise serializers.ValidationError("feature_decisions must be a JSON object keyed by exact CSV column names.")
        if len(decisions) > 500:
            raise serializers.ValidationError("At most 500 flagged feature decisions may be submitted.")
        for column, entry in decisions.items():
            if not isinstance(column, str) or not column.strip() or len(column) > 128 or not isinstance(entry, dict):
                raise serializers.ValidationError("Each feature decision must use a non-empty CSV column name of at most 128 characters and an object value.")
            if set(entry) != {"decision", "reason"}:
                raise serializers.ValidationError(f"Feature '{column}' must contain only decision and reason.")
            decision = entry.get("decision")
            if not isinstance(decision, str) or decision not in {"keep", "exclude"}:
                raise serializers.ValidationError(f"Feature '{column}' must have decision 'keep' or 'exclude'.")
            reason = entry.get("reason")
            if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 1000:
                raise serializers.ValidationError(f"Feature '{column}' requires a research rationale of 1-1000 characters.")

        provenance = value.get("provenance")
        if not isinstance(provenance, dict):
            raise serializers.ValidationError("provenance must be a JSON object.")
        provenance_required = {"dataset_version", "source_url", "licence", "download_date"}
        if provenance_required - set(provenance):
            raise serializers.ValidationError(
                "Provenance requires dataset_version, source_url, licence and download_date."
            )
        limits = {
            "dataset_version": 160,
            "source_url": 2048,
            "licence": 500,
            "download_date": 10,
        }
        for key in provenance_required:
            if not isinstance(provenance[key], str) or not provenance[key].strip() or len(provenance[key].strip()) > limits[key]:
                raise serializers.ValidationError(
                    f"Provenance field '{key}' must be a non-empty string of at most {limits[key]} characters."
                )
        if not provenance["source_url"].startswith(("https://", "http://")):
            raise serializers.ValidationError("provenance.source_url must be an http or https URL.")
        try:
            date.fromisoformat(provenance["download_date"])
        except ValueError as exc:
            raise serializers.ValidationError("provenance.download_date must use YYYY-MM-DD.") from exc

        random_state = value.get("random_state", 42)
        if isinstance(random_state, bool) or not isinstance(random_state, int) or not 0 <= random_state <= 2**32 - 1:
            raise serializers.ValidationError("random_state must be an integer between 0 and 4294967295.")
        n_estimators = value.get("n_estimators", 150)
        if isinstance(n_estimators, bool) or not isinstance(n_estimators, int) or not 10 <= n_estimators <= 1000:
            raise serializers.ValidationError("n_estimators must be an integer between 10 and 1000.")
        max_fpr = value.get("max_benign_fpr", 0.01)
        if isinstance(max_fpr, bool) or not isinstance(max_fpr, (int, float)) or not 0 <= max_fpr <= 1:
            raise serializers.ValidationError("max_benign_fpr must be a number between 0 and 1.")

        return {
            "benign_label": benign_label.strip(),
            "feature_decisions": decisions,
            "provenance": {key: str(provenance[key]).strip() for key in provenance_required},
            "random_state": random_state,
            "n_estimators": n_estimators,
            "max_benign_fpr": float(max_fpr),
        }

    class Meta:
        model = DetectionRun
        fields = "__all__"
        read_only_fields = (
            "id", "created_by", "created_at", "updated_at", "status",
            "started_at", "completed_at", "rows_processed", "summary",
            "artifact_file",
        )


class AlertSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        alert = self.instance
        if user and user.is_authenticated and alert and not (
            user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()
        ):
            dataset = alert.detection_run.dataset
            if dataset.project_id:
                if not _can_access_project(user, dataset.project, write=True):
                    raise serializers.ValidationError("Only project managers, analysts or researchers can update alerts in this project.")
            elif alert.detection_run.created_by_id != user.pk:
                raise serializers.ValidationError("You cannot update an alert from another user's dataset.")
        return attrs

    class Meta:
        model = Alert
        fields = "__all__"
        read_only_fields = (
            "id", "created_at", "updated_at", "detection_run",
            "record_reference", "predicted_label", "severity", "confidence", "explanation",
        )


class InvestigationSerializer(serializers.ModelSerializer):
    assigned_to_username = serializers.ReadOnlyField(source="assigned_to.username")

    def validate_alert(self, alert):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user and user.is_authenticated and not (
            user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()
        ) and alert.detection_run.created_by_id != user.pk and not (
            alert.detection_run.dataset.project_id and _can_access_project(user, alert.detection_run.dataset.project, write=True)
        ):
            raise serializers.ValidationError("You cannot open an investigation for an alert outside your workspace or research project.")
        return alert

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        investigation_alert = attrs.get("alert", self.instance.alert if self.instance else None)
        if user and user.is_authenticated and investigation_alert and not (
            user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()
        ):
            project = investigation_alert.detection_run.dataset.project
            if investigation_alert.detection_run.created_by_id != user.pk and not (
                project and _can_access_project(user, project, write=True)
            ) and not (
                self.instance and self.instance.assigned_to_id == user.pk
            ):
                raise serializers.ValidationError("You cannot modify an investigation outside your workspace or assigned cases.")
        return attrs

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


class InvestigationEventSerializer(serializers.ModelSerializer):
    actor_username = serializers.ReadOnlyField(source="actor.username")

    def validate_investigation(self, investigation):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user and user.is_authenticated and not (
            user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()
        ) and investigation.alert.detection_run.created_by_id != user.pk and not (
            investigation.alert.detection_run.dataset.project_id and _can_access_project(user, investigation.alert.detection_run.dataset.project, write=True)
        ) and investigation.assigned_to_id != user.pk:
            raise serializers.ValidationError("You cannot add a timeline note to an investigation outside your workspace or research project.")
        return investigation

    def validate_message(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("A timeline note cannot be empty.")
        if len(value) > 5000:
            raise serializers.ValidationError("Timeline notes must be 5,000 characters or fewer.")
        return value

    class Meta:
        model = InvestigationEvent
        fields = ("id", "investigation", "actor", "actor_username", "event_type", "message", "metadata", "created_at")
        read_only_fields = ("id", "actor", "actor_username", "event_type", "metadata", "created_at")


class CrossDatasetEvaluationSerializer(serializers.ModelSerializer):
    created_by = serializers.ReadOnlyField(source="created_by.username")
    source_dataset_name = serializers.ReadOnlyField(source="source_dataset.name")
    target_dataset_name = serializers.ReadOnlyField(source="target_dataset.name")
    artifact_file = serializers.CharField(source="artifact_file.name", read_only=True)

    def validate_model_version(self, value):
        if value != "sentinelai-baseline-v1":
            raise serializers.ValidationError("Only sentinelai-baseline-v1 is supported for cross-dataset evaluation.")
        return value

    def validate_configuration(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Configuration must be a JSON object.")
        target_provenance = value.get("target_provenance")
        source_configuration = {
            key: item for key, item in value.items() if key != "target_provenance"
        }
        validated = DetectionRunSerializer().validate_configuration(source_configuration)
        if not isinstance(target_provenance, dict):
            raise serializers.ValidationError("target_provenance is required for the external test dataset.")
        target_probe = DetectionRunSerializer().validate_configuration({
            "benign_label": validated["benign_label"],
            "feature_decisions": {},
            "provenance": target_provenance,
        })
        validated["target_provenance"] = target_probe["provenance"]
        return validated

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        source = attrs.get("source_dataset", getattr(self.instance, "source_dataset", None))
        target = attrs.get("target_dataset", getattr(self.instance, "target_dataset", None))
        if source is None or target is None:
            raise serializers.ValidationError("Both source_dataset and target_dataset are required.")
        if source.pk == target.pk:
            raise serializers.ValidationError("Choose two different datasets for an external evaluation.")
        if source.status != DatasetRecord.Status.APPROVED or target.status != DatasetRecord.Status.APPROVED:
            raise serializers.ValidationError("Both datasets must have separate human research approval.")
        if not source.source_file or not target.source_file:
            raise serializers.ValidationError("Both approved datasets must have stored source CSV files.")
        if source.target_column != target.target_column:
            raise serializers.ValidationError(
                "The first cross-dataset release requires the same exact target-column name on both datasets."
            )
        is_admin = bool(user and user.is_authenticated and (
            user.is_staff or user.is_superuser
            or user.groups.filter(name="Administrator").exists()
        ))
        if user and user.is_authenticated and not is_admin:
            for dataset in (source, target):
                if dataset.created_by_id != user.pk and not (
                    dataset.project_id and _can_access_project(user, dataset.project, write=True)
                ):
                    raise serializers.ValidationError(
                        "You can evaluate only datasets you own or can access through a research project."
                    )
        return attrs

    class Meta:
        model = CrossDatasetEvaluation
        fields = (
            "id", "source_dataset", "source_dataset_name",
            "target_dataset", "target_dataset_name", "model_version",
            "configuration", "summary", "artifact_file", "status",
            "created_by", "started_at", "completed_at", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "summary", "artifact_file", "status", "created_by",
            "started_at", "completed_at", "created_at", "updated_at",
        )


class SecurityCaseSerializer(serializers.ModelSerializer):
    alerts = serializers.PrimaryKeyRelatedField(queryset=Alert.objects.all(), many=True, required=False)
    alert_count = serializers.SerializerMethodField()
    created_by_username = serializers.ReadOnlyField(source="created_by.username")
    assigned_to_username = serializers.ReadOnlyField(source="assigned_to.username")

    def get_alert_count(self, instance):
        return instance.alerts.count()

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("A case title is required.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        is_admin = bool(user and user.is_authenticated and (
            user.is_staff or user.is_superuser
            or user.groups.filter(name="Administrator").exists()
        ))
        project = attrs.get("project", self.instance.project if self.instance else None)
        alerts_were_supplied = "alerts" in attrs
        alerts = attrs.get("alerts")
        if alerts is None and self.instance is not None:
            alerts = list(self.instance.alerts.select_related("detection_run__dataset").all())
        alerts = alerts or []

        assigned_case = bool(
            self.instance and user and self.instance.assigned_to_id == user.pk
        )
        if project and user and not _can_access_project(user, project, write=True):
            if not assigned_case or "project" in attrs or alerts_were_supplied:
                raise serializers.ValidationError({
                    "project": "You do not have permission to add cases to or change this research project."
                })
        if assigned_case and not is_admin and (
            "project" in attrs or alerts_were_supplied
        ):
            raise serializers.ValidationError(
                "Assigned analysts may update case progress but cannot change project scope or linked alerts."
            )

        if user and user.is_authenticated and not is_admin:
            case_owner_id = self.instance.created_by_id if self.instance else user.pk
            if project:
                if any(alert.detection_run.dataset.project_id != project.pk for alert in alerts):
                    raise serializers.ValidationError(
                        "A project case can include only alerts generated from datasets in that same project."
                    )
            elif any(alert.detection_run.created_by_id != case_owner_id for alert in alerts):
                raise serializers.ValidationError(
                    "A personal case can include only alerts generated from the case owner's datasets."
                )

            assignee = attrs.get("assigned_to", self.instance.assigned_to if self.instance else None)
            if assignee and assignee.pk != user.pk:
                raise serializers.ValidationError(
                    "You can assign a case only to yourself; administrators manage other assignments."
                )
        return attrs

    class Meta:
        model = SecurityCase
        fields = (
            "id", "case_reference", "project", "title", "description", "priority", "status",
            "outcome", "resolution_notes", "alerts", "alert_count",
            "assigned_to", "assigned_to_username", "created_by",
            "created_by_username", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "case_reference", "alert_count", "created_by",
            "created_by_username", "assigned_to_username", "created_at", "updated_at",
        )


class CaseEventSerializer(serializers.ModelSerializer):
    actor_username = serializers.ReadOnlyField(source="actor.username")

    def validate_case(self, case):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user and user.is_authenticated and not (
            user.is_staff or user.is_superuser
            or user.groups.filter(name="Administrator").exists()
        ) and case.created_by_id != user.pk and case.assigned_to_id != user.pk and not (
            case.project_id and _can_access_project(user, case.project, write=True)
        ):
            raise serializers.ValidationError("You cannot access another user's case timeline.")
        return case

    def validate_message(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("A case timeline note cannot be empty.")
        if len(value) > 5000:
            raise serializers.ValidationError("Case timeline notes must be 5,000 characters or fewer.")
        return value

    class Meta:
        model = CaseEvent
        fields = ("id", "case", "actor", "actor_username", "event_type", "message", "metadata", "created_at")
        read_only_fields = ("id", "actor", "actor_username", "event_type", "metadata", "created_at")


class EvidenceAttachmentSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)
    download_url = serializers.SerializerMethodField()

    def get_download_url(self, instance):
        return f"/api/case-evidence/{instance.pk}/download/"

    def validate_case(self, case):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user and user.is_authenticated and not (
            user.is_staff or user.is_superuser
            or user.groups.filter(name="Administrator").exists()
        ) and case.created_by_id != user.pk and case.assigned_to_id != user.pk and not (
            case.project_id and _can_access_project(user, case.project, write=True)
        ):
            raise serializers.ValidationError("You cannot attach evidence to another user's case.")
        return case

    def validate_file(self, uploaded):
        if uploaded.size <= 0 or uploaded.size > settings.MAX_EVIDENCE_ATTACHMENT_BYTES:
            raise serializers.ValidationError(
                f"Evidence files must be between 1 byte and {settings.MAX_EVIDENCE_ATTACHMENT_BYTES} bytes."
            )
        suffix = Path(uploaded.name).suffix.lower()
        content_type = (uploaded.content_type or "").lower()
        allowed = {
            ".pdf": {"application/pdf"},
            ".png": {"image/png"},
            ".jpg": {"image/jpeg"},
            ".jpeg": {"image/jpeg"},
            ".csv": {"text/csv", "text/plain", "application/vnd.ms-excel"},
            ".txt": {"text/plain"},
            ".json": {"application/json", "text/plain"},
        }
        if suffix not in allowed or content_type not in allowed[suffix]:
            raise serializers.ValidationError("Supported evidence formats are PDF, PNG, JPEG, CSV, TXT and JSON.")
        header = uploaded.read(16)
        uploaded.seek(0)
        if suffix == ".pdf" and not header.startswith(b"%PDF-"):
            raise serializers.ValidationError("The uploaded file does not have a valid PDF signature.")
        if suffix == ".png" and not header.startswith(b"\x89PNG\r\n\x1a\n"):
            raise serializers.ValidationError("The uploaded file does not have a valid PNG signature.")
        if suffix in {".jpg", ".jpeg"} and not header.startswith(b"\xff\xd8\xff"):
            raise serializers.ValidationError("The uploaded file does not have a valid JPEG signature.")
        if suffix in {".csv", ".txt", ".json"}:
            sample = uploaded.read(4096)
            uploaded.seek(0)
            if b"\\x00" in sample:
                raise serializers.ValidationError("Text evidence must not contain binary null bytes.")
            try:
                sample.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise serializers.ValidationError("Text evidence must use UTF-8 encoding.") from exc
        return uploaded

    class Meta:
        model = EvidenceAttachment
        fields = (
            "id", "case", "file", "file_name", "content_type", "file_size",
            "sha256", "description", "uploaded_by", "download_url", "created_at",
            "scan_status", "scan_engine", "scan_detail", "scanned_at",
            "retention_until", "legal_hold", "purged_at",
        )
        read_only_fields = (
            "id", "file_name", "content_type", "file_size", "sha256",
            "uploaded_by", "download_url", "created_at",
            "scan_status", "scan_engine", "scan_detail", "scanned_at",
            "retention_until", "legal_hold", "purged_at",
        )


class UserNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserNotification
        fields = (
            "id", "category", "title", "message", "action_url",
            "is_read", "created_at", "read_at",
        )
        read_only_fields = (
            "id", "category", "title", "message", "action_url",
            "created_at", "read_at",
        )

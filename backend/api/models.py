import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class DatasetRecord(TimestampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        VALIDATED = "validated", "Basic checks passed"
        APPROVED = "approved", "Research review approved"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160)
    project = models.ForeignKey("api.ResearchProject", on_delete=models.SET_NULL, null=True, blank=True, related_name="datasets")
    source = models.CharField(max_length=80, default="CICIDS2017")
    file_name = models.CharField(max_length=255)
    source_file = models.FileField(upload_to="sentinelai/datasets/%Y/%m/", blank=True, max_length=512)
    validation_report = models.JSONField(default=dict, blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    row_count = models.PositiveBigIntegerField(null=True, blank=True)
    feature_count = models.PositiveIntegerField(null=True, blank=True)
    target_column = models.CharField(max_length=128, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sentinel_datasets"
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"], name="api_dataset_status_319183_idx")]

    def __str__(self):
        return self.name


class DetectionRun(TimestampedModel):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey(DatasetRecord, on_delete=models.PROTECT, related_name="runs")
    model_version = models.CharField(max_length=100)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.QUEUED)
    rows_processed = models.PositiveBigIntegerField(default=0)
    summary = models.JSONField(default=dict, blank=True)
    configuration = models.JSONField(default=dict, blank=True)
    artifact_file = models.FileField(upload_to="sentinelai/models/%Y/%m/", blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sentinel_runs"
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"])]

    def __str__(self):
        return f"{self.model_version} — {self.status}"


class Alert(TimestampedModel):
    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        NEW = "new", "New"
        INVESTIGATING = "investigating", "Investigating"
        RESOLVED = "resolved", "Resolved"
        FALSE_POSITIVE = "false_positive", "False positive"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    detection_run = models.ForeignKey(DetectionRun, on_delete=models.CASCADE, related_name="alerts")
    record_reference = models.PositiveBigIntegerField()
    predicted_label = models.CharField(max_length=100)
    severity = models.CharField(max_length=12, choices=Severity.choices)
    confidence = models.DecimalField(
        max_digits=7, decimal_places=6,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
    )
    explanation = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "severity", "created_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["detection_run", "record_reference"],
                name="unique_alert_per_run_record",
            )
        ]

    def __str__(self):
        return f"{self.predicted_label} ({self.severity})"


class Investigation(TimestampedModel):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        INVESTIGATING = "investigating", "Investigating"
        RESOLVED = "resolved", "Resolved"

    class Outcome(models.TextChoices):
        PENDING = "pending", "Pending"
        TRUE_POSITIVE = "true_positive", "True positive"
        FALSE_POSITIVE = "false_positive", "False positive"
        INCONCLUSIVE = "inconclusive", "Inconclusive"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    alert = models.OneToOneField(Alert, on_delete=models.CASCADE, related_name="investigation")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="sentinel_investigations",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    outcome = models.CharField(max_length=20, choices=Outcome.choices, default=Outcome.PENDING)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Investigation for alert {self.alert_id}"


class AuditEvent(models.Model):
    class Action(models.TextChoices):
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        STATUS_CHANGE = "status_change", "Status change"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="sentinel_audit_events",
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    entity_type = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=64)
    summary = models.CharField(max_length=255)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity_type", "entity_id", "created_at"])]

    def __str__(self):
        return f"{self.action}: {self.entity_type} {self.entity_id}"


class MpesaPayment(TimestampedModel):
    class Status(models.TextChoices):
        INITIATING = "initiating", "Initiating"
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sentinel_payments")
    plan_code = models.CharField(max_length=64)
    amount = models.PositiveIntegerField()
    phone_number = models.CharField(max_length=12)
    merchant_request_id = models.CharField(max_length=100, blank=True)
    checkout_request_id = models.CharField(max_length=100, null=True, blank=True, unique=True)
    mpesa_receipt_number = models.CharField(max_length=32, blank=True)
    result_code = models.CharField(max_length=32, blank=True)
    result_description = models.CharField(max_length=500, blank=True)
    callback_data = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.INITIATING)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "status", "created_at"], name="api_mpesapa_user_id_cbf5f3_idx")]

    def __str__(self):
        return f"{self.plan_code} · {self.status} · KSh {self.amount}"


class Subscription(TimestampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sentinel_subscription")
    plan_code = models.CharField(max_length=64, default="free")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    starts_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    last_payment = models.ForeignKey(MpesaPayment, on_delete=models.SET_NULL, null=True, blank=True, related_name="subscriptions")

    def __str__(self):
        return f"{self.user} · {self.plan_code} · {self.status}"


class InvestigationEvent(models.Model):
    class EventType(models.TextChoices):
        NOTE = "note", "Analyst note"
        CREATED = "created", "Investigation opened"
        STATUS_CHANGED = "status_changed", "Status changed"
        ASSIGNMENT_CHANGED = "assignment_changed", "Assignment changed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    investigation = models.ForeignKey(
        Investigation, on_delete=models.CASCADE, related_name="timeline_events"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="sentinel_investigation_events",
    )
    event_type = models.CharField(max_length=24, choices=EventType.choices, default=EventType.NOTE)
    message = models.TextField(max_length=5000)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["investigation", "created_at"], name="api_inv_event_inv_created_idx")]

    def __str__(self):
        return f"{self.event_type}: investigation {self.investigation_id}"

class CrossDatasetEvaluation(TimestampedModel):
    """A source-trained model evaluated on a separately approved external dataset."""

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_dataset = models.ForeignKey(
        DatasetRecord, on_delete=models.PROTECT, related_name="source_evaluations"
    )
    target_dataset = models.ForeignKey(
        DatasetRecord, on_delete=models.PROTECT, related_name="target_evaluations"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="sentinel_cross_dataset_evaluations",
    )
    model_version = models.CharField(max_length=100, default="sentinelai-baseline-v1")
    configuration = models.JSONField(default=dict)
    summary = models.JSONField(default=dict, blank=True)
    artifact_file = models.FileField(
        upload_to="sentinelai/cross-evaluations/%Y/%m/", blank=True
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.QUEUED)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"], name="api_cross_eval_status_idx")]

    def __str__(self):
        return f"{self.source_dataset} → {self.target_dataset} · {self.status}"

class SecurityCase(TimestampedModel):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        INVESTIGATING = "investigating", "Investigating"
        CONTAINED = "contained", "Contained"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    class Outcome(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        FALSE_POSITIVE = "false_positive", "False positive"
        INCONCLUSIVE = "inconclusive", "Inconclusive"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case_reference = models.CharField(max_length=36, unique=True, default=uuid.uuid4)
    project = models.ForeignKey("api.ResearchProject", on_delete=models.SET_NULL, null=True, blank=True, related_name="cases")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=12, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    outcome = models.CharField(max_length=20, choices=Outcome.choices, default=Outcome.PENDING)
    resolution_notes = models.TextField(blank=True)
    alerts = models.ManyToManyField(Alert, related_name="security_cases", blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="sentinel_assigned_cases",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="sentinel_created_cases",
    )

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["status", "priority"], name="api_case_status_priority_idx")]

    def __str__(self):
        return f"{self.case_reference} · {self.title}"


class CaseEvent(models.Model):
    class EventType(models.TextChoices):
        CREATED = "created", "Case opened"
        NOTE = "note", "Analyst note"
        STATUS_CHANGED = "status_changed", "Status changed"
        ASSIGNMENT_CHANGED = "assignment_changed", "Assignment changed"
        OUTCOME_CHANGED = "outcome_changed", "Outcome changed"
        RESOLUTION_UPDATED = "resolution_updated", "Resolution updated"
        EVIDENCE_ADDED = "evidence_added", "Evidence added"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case = models.ForeignKey(SecurityCase, on_delete=models.CASCADE, related_name="timeline_events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="sentinel_case_events",
    )
    event_type = models.CharField(max_length=24, choices=EventType.choices, default=EventType.NOTE)
    message = models.TextField(max_length=5000)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["case", "created_at"], name="api_case_event_created_idx")]

    def __str__(self):
        return f"{self.event_type}: case {self.case_id}"


class EvidenceAttachment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case = models.ForeignKey(SecurityCase, on_delete=models.CASCADE, related_name="evidence")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="sentinel_case_evidence",
    )
    file = models.FileField(upload_to="sentinelai/evidence/%Y/%m/", max_length=512, blank=True)
    file_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    file_size = models.PositiveBigIntegerField()
    class ScanStatus(models.TextChoices):
        PENDING = "pending", "Awaiting malware scan"
        CLEAN = "clean", "Scan passed"
        INFECTED = "infected", "Malware detected"
        ERROR = "error", "Scan unavailable or failed"

    sha256 = models.CharField(max_length=64)
    description = models.CharField(max_length=500, blank=True)
    scan_status = models.CharField(max_length=12, choices=ScanStatus.choices, default=ScanStatus.PENDING)
    scan_engine = models.CharField(max_length=80, blank=True)
    scan_detail = models.CharField(max_length=255, blank=True)
    scanned_at = models.DateTimeField(null=True, blank=True)
    retention_until = models.DateField(null=True, blank=True)
    legal_hold = models.BooleanField(default=False)
    purged_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["case", "created_at"], name="api_evidence_case_created_idx")]

    def __str__(self):
        return f"{self.file_name} · {self.case.case_reference}"

class UserNotification(models.Model):
    class Category(models.TextChoices):
        DATASET = "dataset", "Dataset"
        RESEARCH = "research", "Research"
        CASE = "case", "Case"
        SECURITY = "security", "Security"
        BILLING = "billing", "Billing"
        SYSTEM = "system", "System"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="sentinel_notifications",
    )
    category = models.CharField(max_length=16, choices=Category.choices, default=Category.SYSTEM)
    title = models.CharField(max_length=160)
    message = models.TextField(max_length=1000)
    action_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "is_read", "created_at"], name="api_notice_user_read_idx")]

    def __str__(self):
        return f"{self.title} · {self.user}"



# Register the institutional and threat-intelligence models with Django.
from .workspace_models import (  # noqa: E402,F401
    InstitutionWorkspace, WorkspaceMembership, ResearchProject,
    ProjectMembership, ThreatIntelligenceRecord, WorkspaceInvitation,
)

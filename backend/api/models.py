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
        indexes = [models.Index(fields=["status", "created_at"])]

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
        indexes = [models.Index(fields=["status", "severity", "created_at"], name="api_livefind_status_2f21a1_idx")]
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


class NetworkSensor(TimestampedModel):
    """An explicitly registered sensor authorised to submit flow telemetry."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sentinel_network_sensors")
    name = models.CharField(max_length=120)
    token_sha256 = models.CharField(max_length=64, unique=True)
    active = models.BooleanField(default=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["owner", "active"], name="api_network_owner_a3e4c1_idx")]

    def __str__(self):
        return f"{self.name} ({'active' if self.active else 'disabled'})"


class LiveTelemetryEvent(models.Model):
    """Normalised network-flow event received from an authorised sensor."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sensor = models.ForeignKey(NetworkSensor, on_delete=models.CASCADE, related_name="events")
    event_id = models.CharField(max_length=128)
    observed_at = models.DateTimeField()
    event_type = models.CharField(max_length=40, default="network_flow")
    source_ip = models.GenericIPAddressField(null=True, blank=True)
    destination_ip = models.GenericIPAddressField(null=True, blank=True)
    source_port = models.PositiveIntegerField(null=True, blank=True)
    destination_port = models.PositiveIntegerField(null=True, blank=True)
    protocol = models.CharField(max_length=24, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-observed_at"]
        constraints = [
            models.UniqueConstraint(fields=["sensor", "event_id"], name="unique_live_event_per_sensor")
        ]
        indexes = [
            models.Index(fields=["sensor", "observed_at"], name="api_live_sensor_4d8b7a_idx"),
            models.Index(fields=["destination_ip", "observed_at"], name="api_live_destip_2a7c91_idx"),
        ]

    def __str__(self):
        return f"{self.event_type} · {self.sensor.name} · {self.observed_at}"


class WorkerHeartbeat(models.Model):
    """Persisted liveness and successful-job evidence for the scheduled ML worker."""

    worker_name = models.CharField(max_length=64, unique=True, default="research")
    last_seen_at = models.DateTimeField(null=True, blank=True)
    last_successful_job_at = models.DateTimeField(null=True, blank=True)
    last_error_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=500, blank=True)
    jobs_processed = models.PositiveBigIntegerField(default=0)
    last_run_id = models.CharField(max_length=64, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "worker heartbeat"
        verbose_name_plural = "worker heartbeats"

    def __str__(self):
        return f"{self.worker_name} · {self.last_seen_at or 'not yet seen'}"

class LiveThreatFinding(TimestampedModel):
    """Explainable finding emitted by an authorised sensor IDS alert."""
    class Status(models.TextChoices):
        NEW = "new", "New"
        INVESTIGATING = "investigating", "Investigating"
        RESOLVED = "resolved", "Resolved"
        FALSE_POSITIVE = "false_positive", "False positive"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.OneToOneField(LiveTelemetryEvent, on_delete=models.CASCADE, related_name="finding")
    sensor = models.ForeignKey(NetworkSensor, on_delete=models.CASCADE, related_name="findings")
    rule_id = models.CharField(max_length=100)
    title = models.CharField(max_length=200)
    severity = models.CharField(max_length=12, choices=Alert.Severity.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    explanation = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "severity", "created_at"], name="api_livefind_status_2f21a1_idx")]

class LiveThreatInvestigation(TimestampedModel):
    class Outcome(models.TextChoices):
        PENDING = "pending", "Pending"
        TRUE_POSITIVE = "true_positive", "True positive"
        FALSE_POSITIVE = "false_positive", "False positive"
        INCONCLUSIVE = "inconclusive", "Inconclusive"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    finding = models.OneToOneField(LiveThreatFinding, on_delete=models.CASCADE, related_name="investigation")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    outcome = models.CharField(max_length=20, choices=Outcome.choices, default=Outcome.PENDING)
    notes = models.TextField(blank=True)
    evidence = models.JSONField(default=list, blank=True)

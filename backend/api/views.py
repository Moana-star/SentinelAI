from pathlib import Path
from datetime import timedelta
import hashlib
import hmac
import logging
import secrets

from vercel.blob import sync as blob_storage

from django.conf import settings
from django.db import DatabaseError, connections, transaction
from django.db.utils import OperationalError
from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .dataset_validation import DatasetUploadError, inspect_uploaded_csv
from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation, NetworkSensor, LiveTelemetryEvent, WorkerHeartbeat, LiveThreatFinding, LiveThreatInvestigation
from .permissions import (
    IsAdministrator,
    IsAnalystOrAdmin,
    IsAnalystOrAdminOrReadOnlyResearch,
    IsResearchRole,
    RESEARCH_GROUPS,
)
from .serializers import (
    AlertSerializer,
    AuditEventSerializer,
    DatasetRecordSerializer,
    DetectionRunSerializer,
    InvestigationSerializer,
)


logger = logging.getLogger(__name__)

@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def health_check(request):
    try:
        connections["default"].ensure_connection()
    except OperationalError:
        return Response(
            {"status": "degraded", "service": "SentinelAI API", "database": "unavailable"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    worker = {
        "status": "not_verified",
        "last_heartbeat": None,
        "last_successful_job": None,
        "last_error_at": None,
        "jobs_processed": 0,
        "last_run_id": None,
        "schema_available": True,
    }
    try:
        heartbeat = WorkerHeartbeat.objects.filter(worker_name="research").first()
        if heartbeat and heartbeat.last_seen_at:
            age = timezone.now() - heartbeat.last_seen_at
            worker["status"] = (
                "stale" if age > timedelta(minutes=30)
                else "degraded" if heartbeat.last_error
                else "online"
            )
            worker["last_heartbeat"] = heartbeat.last_seen_at.isoformat()
            worker["last_successful_job"] = (
                heartbeat.last_successful_job_at.isoformat()
                if heartbeat.last_successful_job_at else None
            )
            worker["last_error_at"] = (
                heartbeat.last_error_at.isoformat() if heartbeat.last_error_at else None
            )
            worker["jobs_processed"] = heartbeat.jobs_processed
            worker["last_run_id"] = heartbeat.last_run_id or None
    except DatabaseError:
        # A missing/unapplied heartbeat migration must not make the API appear offline.
        worker["status"] = "not_verified"
        worker["schema_available"] = False

    return Response({
        "status": "ok",
        "service": "SentinelAI API",
        "database": "connected",
        "worker": worker,
        "message": (
            "Worker is online only when its persisted heartbeat is no older than 30 minutes. "
            "This confirms worker check-in, not live network monitoring."
        ),
    })


def record_audit(request, *, action, instance, summary, metadata=None):
    AuditEvent.objects.create(
        actor=request.user,
        action=action,
        entity_type=instance.__class__.__name__,
        entity_id=str(instance.pk),
        summary=summary[:255],
        metadata=metadata or {},
    )


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
@ensure_csrf_cookie
def csrf_cookie(request):
    return Response({"csrfToken": get_token(request)})


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def session_status(request):
    user = request.user
    if not user.is_authenticated:
        return Response({"authenticated": False})
    return Response({
        "authenticated": True,
        "user_id": user.pk,
        "username": user.get_username(),
        "is_staff": user.is_staff,
        "roles": list(user.groups.values_list("name", flat=True)),
    })


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AnonRateThrottle])
@csrf_protect
def session_login(request):
    username = str(request.data.get("username", "")).strip()
    password = request.data.get("password", "")
    if not username or not isinstance(password, str) or not password:
        return Response(
            {"detail": "Username and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response(
            {"detail": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    if not (
        user.is_staff
        or user.is_superuser
        or user.groups.filter(name__in=RESEARCH_GROUPS).exists()
    ):
        return Response(
            {"detail": "Your account does not have a SentinelAI workspace role."},
            status=status.HTTP_403_FORBIDDEN,
        )
    login(request, user)
    return Response({
        "authenticated": True,
        "username": user.get_username(),
        "is_staff": user.is_staff,
        "roles": list(user.groups.values_list("name", flat=True)),
    })


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def session_logout(request):
    logout(request)
    return Response({"authenticated": False})


def inspect_registered_dataset(dataset):
    """Inspect a completed private Blob upload and persist its real CSV metadata."""
    try:
        with dataset.source_file.open("rb"):
            report = inspect_uploaded_csv(
                dataset.source_file, target_column=dataset.target_column
            )
        report["file_name"] = dataset.file_name
        report["validation_state"] = "complete"
        report["storage"] = "private_vercel_blob"
        report["file_size_bytes"] = dataset.source_file.size
        dataset.sha256 = report["sha256"]
        dataset.row_count = report["row_count"]
        dataset.feature_count = report["feature_count"]
        dataset.target_column = report["target_column"]
        dataset.validation_report = report
        dataset.status = (
            DatasetRecord.Status.VALIDATED
            if report["basic_checks_passed"] else DatasetRecord.Status.PENDING
        )
        dataset.save(update_fields=[
            "sha256", "row_count", "feature_count", "target_column",
            "validation_report", "status", "updated_at",
        ])
    except Exception as exc:
        # Keep registration durable even if storage is temporarily unavailable.
        # Surface a truthful inspection failure instead of returning a 500 and
        # hiding the dataset from the registry.
        logger.exception("Automatic CSV inspection failed for dataset %s", dataset.pk)
        try:
            file_size = dataset.source_file.size
        except Exception:
            file_size = None
        dataset.validation_report = {
            "validation_state": "failed",
            "storage": "private_vercel_blob",
            "file_size_bytes": file_size,
            "error": str(exc)[:1000],
            "message": "The CSV is registered, but automatic inspection could not complete. Check private storage access and retry.",
        }
        dataset.status = DatasetRecord.Status.PENDING
        dataset.save(update_fields=["validation_report", "status", "updated_at"])
    return dataset


class DatasetRecordViewSet(viewsets.ModelViewSet):
    serializer_class = DatasetRecordSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = DatasetRecord.objects.select_related("created_by").all()
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(created_by=user)

    @action(detail=True, methods=["post"], permission_classes=[IsAdministrator], url_path="approve")
    def approve(self, request, pk=None):
        dataset = self.get_object()
        if dataset.status != DatasetRecord.Status.VALIDATED:
            return Response(
                {"detail": "Only datasets that have passed basic CSV validation can be approved."},
                status=status.HTTP_409_CONFLICT,
            )
        report = dataset.validation_report or {}
        if not report.get("basic_checks_passed"):
            return Response(
                {"detail": "The dataset validation report does not confirm that basic checks passed."},
                status=status.HTTP_409_CONFLICT,
            )
        if not dataset.notes.strip():
            return Response(
                {"detail": "Add the human feature and leakage review rationale to dataset notes before approval."},
                status=status.HTTP_409_CONFLICT,
            )
        previous_status = dataset.status
        dataset.status = DatasetRecord.Status.APPROVED
        dataset.save(update_fields=["status", "updated_at"])
        record_audit(
            request, action=AuditEvent.Action.STATUS_CHANGE, instance=dataset,
            summary=f"Research approval granted: {dataset.name}",
            metadata={"previous_status": previous_status, "status": dataset.status},
        )
        return Response(self.get_serializer(dataset).data)

    @action(detail=True, methods=["post"], permission_classes=[IsAdministrator], url_path="reject")
    def reject(self, request, pk=None):
        dataset = self.get_object()
        if dataset.status not in {DatasetRecord.Status.PENDING, DatasetRecord.Status.VALIDATED}:
            return Response(
                {"detail": "Only pending or basic-validated datasets can be rejected."},
                status=status.HTTP_409_CONFLICT,
            )
        previous_status = dataset.status
        dataset.status = DatasetRecord.Status.REJECTED
        dataset.save(update_fields=["status", "updated_at"])
        record_audit(
            request, action=AuditEvent.Action.STATUS_CHANGE, instance=dataset,
            summary=f"Dataset rejected: {dataset.name}",
            metadata={"previous_status": previous_status, "status": dataset.status},
        )
        return Response(self.get_serializer(dataset).data)

    def create(self, request, *args, **kwargs):
        return Response(
            {"detail": "Register datasets through the validated /api/datasets/upload/ endpoint."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="upload",
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload_csv(self, request):
        uploaded_file = request.FILES.get("file")
        if uploaded_file is None:
            return Response({"detail": "A CSV file is required in the 'file' field."}, status=400)
        if uploaded_file.size > settings.MAX_DATASET_UPLOAD_BYTES:
            return Response(
                {"detail": f"File exceeds the {settings.MAX_DATASET_UPLOAD_BYTES}-byte upload limit."},
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )

        target_column = str(request.data.get("target_column", "")).strip()
        try:
            report = inspect_uploaded_csv(uploaded_file, target_column=target_column)
        except DatasetUploadError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        safe_file_name = Path(uploaded_file.name.replace("\\", "/")).name
        dataset_name = str(request.data.get("name", "")).strip() or Path(safe_file_name).stem
        dataset = DatasetRecord.objects.create(
            name=dataset_name[:160],
            source=str(request.data.get("source", "CICIDS2017"))[:80],
            file_name=safe_file_name[:255],
            source_file=uploaded_file,
            sha256=report["sha256"],
            row_count=report["row_count"],
            feature_count=report["feature_count"],
            target_column=report["target_column"],
            status=(
                DatasetRecord.Status.VALIDATED
                if report["basic_checks_passed"] else DatasetRecord.Status.PENDING
            ),
            validation_report=report,
            notes=str(request.data.get("notes", "")),
            created_by=request.user,
        )
        record_audit(
            request,
            action=AuditEvent.Action.CREATE,
            instance=dataset,
            summary=f"Uploaded dataset: {dataset.name}",
            metadata={
                "sha256": dataset.sha256,
                "row_count": dataset.row_count,
                "basic_checks_passed": report["basic_checks_passed"],
            },
        )
        return Response(self.get_serializer(dataset).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="finalize-client-upload")
    def finalize_client_upload(self, request):
        """Register a completed private Blob upload without buffering its contents in a Function."""
        pathname = str(request.data.get("pathname", "")).strip()
        if not pathname.endswith(".csv") or "\\" in pathname or any(part in {"", ".", ".."} for part in pathname.split("/")):
            return Response({"detail": "A valid CSV Blob pathname is required."}, status=400)

        expected_prefix = f"sentinelai/pending/{request.user.pk}/"
        if not pathname.startswith(expected_prefix):
            return Response({"detail": "This upload does not belong to the authenticated account."}, status=403)

        existing = DatasetRecord.objects.filter(source_file=pathname, created_by=request.user).first()
        if existing:
            if (existing.validation_report or {}).get("validation_state") == "pending":
                inspect_registered_dataset(existing)
            return Response(self.get_serializer(existing).data, status=status.HTTP_200_OK)

        try:
            metadata = blob_storage.head_blob(pathname)
        except Exception:
            return Response({"detail": "The private uploaded file could not be verified in Blob storage."}, status=400)

        maximum_size = int(getattr(settings, "MAX_DATASET_FILE_BYTES", 2 * 1024 * 1024 * 1024))
        if metadata.size <= 0 or metadata.size > maximum_size:
            try:
                blob_storage.delete_blob(pathname)
            except Exception:
                pass
            return Response(
                {"detail": f"CSV size must be between 1 byte and {maximum_size} bytes."},
                status=413,
            )

        safe_file_name = Path(str(request.data.get("file_name", "dataset.csv")).replace("\\\\", "/")).name
        if not safe_file_name.lower().endswith(".csv"):
            return Response({"detail": "Only .csv files are accepted."}, status=400)
        dataset_name = str(request.data.get("name", "")).strip() or Path(safe_file_name).stem
        target_column = str(request.data.get("target_column", "")).strip()
        if not target_column:
            return Response({"detail": "A target column name is required for later CSV validation."}, status=400)

        dataset = DatasetRecord(
            name=dataset_name[:160],
            source=str(request.data.get("source", "CICIDS2017"))[:80],
            file_name=safe_file_name[:255],
            target_column=target_column[:128],
            sha256="",
            status=DatasetRecord.Status.PENDING,
            validation_report={
                "validation_state": "pending",
                "storage": "private_vercel_blob",
                "file_size_bytes": metadata.size,
                "message": "Upload verified. CSV structure, checksum, labels and feature schema have not yet been inspected.",
            },
            notes=str(request.data.get("notes", "")),
            created_by=request.user,
        )
        dataset.source_file.name = pathname
        dataset.save()
        # Inspect the completed private upload before returning its registry record.
        inspect_registered_dataset(dataset)
        record_audit(
            request,
            action=AuditEvent.Action.CREATE,
            instance=dataset,
            summary=f"Registered private CSV upload: {dataset.name}",
            metadata={"file_size_bytes": metadata.size, "validation_state": "pending"},
        )
        return Response(self.get_serializer(dataset).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="inspect")
    def inspect(self, request, pk=None):
        """Retry inspection for an already registered private CSV."""
        dataset = self.get_object()
        if dataset.status == DatasetRecord.Status.APPROVED:
            return Response({"detail": "Approved datasets cannot be re-inspected without a new registration."}, status=409)
        if not dataset.source_file:
            return Response({"detail": "The dataset has no stored CSV file."}, status=400)
        try:
            inspect_registered_dataset(dataset)
        except Exception:
            return Response({"detail": "The private CSV could not be read for inspection. Check Blob access and retry."}, status=503)
        return Response(self.get_serializer(dataset).data)

    def perform_update(self, serializer):
        instance = serializer.save()
        record_audit(
            self.request, action=AuditEvent.Action.UPDATE, instance=instance,
            summary=f"Updated dataset: {instance.name}",
        )


class DetectionRunViewSet(viewsets.ModelViewSet):
    serializer_class = DetectionRunSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = DetectionRun.objects.select_related("dataset", "created_by").all()
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(created_by=user)

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Queued detection run using model {instance.model_version}",
        )


class AlertViewSet(viewsets.ModelViewSet):
    serializer_class = AlertSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = Alert.objects.select_related("detection_run", "detection_run__dataset").all()
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(detection_run__created_by=user)

    def perform_update(self, serializer):
        previous_status = self.get_object().status
        instance = serializer.save()
        action = (
            AuditEvent.Action.STATUS_CHANGE
            if previous_status != instance.status else AuditEvent.Action.UPDATE
        )
        record_audit(
            self.request, action=action, instance=instance,
            summary=f"Updated alert {instance.pk}",
            metadata={"previous_status": previous_status, "status": instance.status},
        )


class InvestigationViewSet(viewsets.ModelViewSet):
    serializer_class = InvestigationSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = Investigation.objects.select_related("alert", "assigned_to").all()
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(alert__detection_run__created_by=user)

    def perform_create(self, serializer):
        instance = serializer.save()
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Opened investigation for alert {instance.alert_id}",
        )

    def perform_update(self, serializer):
        previous_status = self.get_object().status
        instance = serializer.save()
        action = (
            AuditEvent.Action.STATUS_CHANGE
            if previous_status != instance.status else AuditEvent.Action.UPDATE
        )
        record_audit(
            self.request, action=action, instance=instance,
            summary=f"Updated investigation {instance.pk}",
            metadata={"previous_status": previous_status, "status": instance.status},
        )


class AuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditEventSerializer
    permission_classes = [IsResearchRole]
    queryset = AuditEvent.objects.select_related("actor").all()

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(actor=user)


@api_view(["GET"])
@permission_classes([IsResearchRole])
def overview(request):
    user = request.user
    is_admin = user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()
    datasets = DatasetRecord.objects.all() if is_admin else DatasetRecord.objects.filter(created_by=user)
    runs = DetectionRun.objects.all() if is_admin else DetectionRun.objects.filter(created_by=user)
    alerts = Alert.objects.all() if is_admin else Alert.objects.filter(detection_run__created_by=user)
    investigations = Investigation.objects.all() if is_admin else Investigation.objects.filter(alert__detection_run__created_by=user)
    return Response({
        "datasets": datasets.count(),
        "validated_datasets": datasets.filter(status=DatasetRecord.Status.VALIDATED).count(),
        "approved_datasets": datasets.filter(status=DatasetRecord.Status.APPROVED).count(),
        "detection_runs": runs.count(),
        "active_runs": runs.filter(status__in=[DetectionRun.Status.QUEUED, DetectionRun.Status.RUNNING]).count(),
        "alerts": alerts.count(),
        "open_alerts": alerts.filter(status__in=[Alert.Status.NEW, Alert.Status.INVESTIGATING]).count(),
        "critical_alerts": alerts.filter(severity=Alert.Severity.CRITICAL).exclude(
            status__in=[Alert.Status.RESOLVED, Alert.Status.FALSE_POSITIVE]
        ).count(),
        "open_investigations": investigations.exclude(status=Investigation.Status.RESOLVED).count(),
    })


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AnonRateThrottle])
@csrf_protect
def register_account(request):
    """Create a least-privilege Research Evaluator account; never grant staff access."""
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Group
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError

    User = get_user_model()
    username = str(request.data.get("username", "")).strip()
    email = str(request.data.get("email", "")).strip().lower()
    password = request.data.get("password", "")
    if not username or not email or not isinstance(password, str) or not password:
        return Response({"detail": "Username, email and password are required."}, status=400)
    if len(username) > 150 or any(char.isspace() for char in username):
        return Response({"detail": "Use a username of up to 150 characters without spaces."}, status=400)
    if User.objects.filter(username__iexact=username).exists():
        return Response({"detail": "That username is unavailable. Choose another."}, status=400)
    if User.objects.filter(email__iexact=email).exists():
        return Response({"detail": "An account with that email already exists."}, status=400)

    candidate = User(username=username, email=email)
    try:
        validate_password(password, user=candidate)
    except ValidationError as exc:
        return Response({"password": list(exc.messages)}, status=400)
    try:
        user = User.objects.create_user(username=username, email=email, password=password)
        evaluator_group, _ = Group.objects.get_or_create(name="Research Evaluator")
        user.groups.add(evaluator_group)
    except Exception:
        # Do not leave a partially-created account if role assignment fails.
        if "user" in locals():
            user.delete()
        return Response({"detail": "Account creation is temporarily unavailable. Please try again."}, status=503)
    return Response({
        "created": True,
        "detail": "Your SentinelAI account has been created. Sign in to continue.",
        "username": user.get_username(),
        "roles": ["Research Evaluator"],
    }, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([__import__("rest_framework.throttling", fromlist=["AnonRateThrottle"]).AnonRateThrottle])
@csrf_protect
def request_password_reset(request):
    """Send a time-limited, single-use password reset link without revealing account existence."""
    import logging
    from django.contrib.auth import get_user_model
    from django.contrib.auth.tokens import default_token_generator
    from django.core.mail import send_mail
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    logger = logging.getLogger(__name__)
    email = str(request.data.get("email", "")).strip().lower()
    generic = {"detail": "If an active account uses that email, a password reset link will be sent."}
    if not email or len(email) > 254:
        return Response(generic, status=200)

    User = get_user_model()
    users = User.objects.filter(email__iexact=email, is_active=True).exclude(password="")
    try:
        for user in users:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = (
                f"{settings.FRONTEND_BASE_URL}/?password-reset=1"
                f"&uid={uid}&token={token}"
            )
            send_mail(
                "Reset your SentinelAI password",
                (
                    f"Hello {user.get_username()},\n\n"
                    "We received a request to reset your SentinelAI password. "
                    "Use the secure link below to choose a new password. "
                    "The link expires and can only be used once.\n\n"
                    f"{reset_url}\n\n"
                    "If you did not request this change, you can ignore this email."
                ),
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
    except Exception:
        logger.exception("SentinelAI password reset email delivery failed")
        return Response(
            {"detail": "Password reset email delivery is temporarily unavailable. Please try again later."},
            status=503,
        )
    return Response(generic, status=200)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([__import__("rest_framework.throttling", fromlist=["AnonRateThrottle"]).AnonRateThrottle])
@csrf_protect
def confirm_password_reset(request):
    """Validate a Django one-time reset token and set a new password."""
    from django.contrib.auth import get_user_model
    from django.contrib.auth.password_validation import validate_password
    from django.contrib.auth.tokens import default_token_generator
    from django.core.exceptions import ValidationError
    from django.utils.encoding import force_str
    from django.utils.http import urlsafe_base64_decode

    uid = str(request.data.get("uid", "")).strip()
    token = str(request.data.get("token", "")).strip()
    password = request.data.get("password", "")
    if not uid or not token or not isinstance(password, str) or not password:
        return Response({"detail": "The reset link or new password is missing."}, status=400)
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = get_user_model().objects.get(pk=user_id, is_active=True)
    except (ValueError, TypeError, OverflowError, get_user_model().DoesNotExist):
        return Response({"detail": "This password reset link is invalid or has expired. Request a new one."}, status=400)
    if not default_token_generator.check_token(user, token):
        return Response({"detail": "This password reset link is invalid or has expired. Request a new one."}, status=400)
    try:
        validate_password(password, user=user)
    except ValidationError as exc:
        return Response({"password": list(exc.messages)}, status=400)
    user.set_password(password)
    user.save(update_fields=["password"])
    return Response({"reset": True, "detail": "Your password has been updated. You can now sign in."})


def classify_live_event(event):
    """Create a finding only for a structurally valid, explicit Suricata EVE alert."""
    payload = event.payload if isinstance(event.payload, dict) else {}
    # Never infer a threat from a flow record, even if its arbitrary payload
    # happens to contain a field named "signature" or "alert".
    if (event.event_type or "").casefold() != "alert":
        return None
    alert_data = payload.get("alert")
    if not isinstance(alert_data, dict) or not alert_data:
        return None
    signature = str(alert_data.get("signature") or "").strip()
    signature_id = alert_data.get("signature_id")
    if not signature and signature_id in (None, ""):
        return None
    raw_severity = alert_data.get("severity", payload.get("severity", 3))
    try:
        raw_severity = int(raw_severity)
    except (TypeError, ValueError):
        raw_severity = 3
    severity = Alert.Severity.CRITICAL if raw_severity <= 1 else (
        Alert.Severity.HIGH if raw_severity == 2 else Alert.Severity.MEDIUM
    )
    rule_id = str(signature_id or "SURICATA-ALERT")[:100]
    title = (signature or str(alert_data.get("category") or "Suricata IDS alert"))[:200]
    evidence = {
        "source": "authorised_sensor_suricata_alert",
        "rule_id": rule_id,
        "signature": signature or None,
        "category": alert_data.get("category") or payload.get("category"),
        "sensor_severity": raw_severity,
        "observed_at": event.observed_at.isoformat(),
        "source_ip": event.source_ip,
        "destination_ip": event.destination_ip,
        "source_port": event.source_port,
        "destination_port": event.destination_port,
        "protocol": event.protocol,
        "explanation": "The registered sensor emitted an explicit IDS rule alert. Severity is mapped from the sensor rule; it is not a calibrated ML probability or independent proof of compromise.",
    }
    return LiveThreatFinding.objects.get_or_create(
        event=event,
        defaults={"sensor": event.sensor, "rule_id": rule_id, "title": title,
                  "severity": severity, "explanation": evidence},
    )


@api_view(["GET", "POST"])
@permission_classes([IsAnalystOrAdmin])
def manage_network_sensors(request):
    """List owned sensors or register one and reveal its token exactly once."""
    is_admin = request.user.is_staff or request.user.is_superuser or request.user.groups.filter(name="Administrator").exists()
    queryset = NetworkSensor.objects.all() if is_admin else NetworkSensor.objects.filter(owner=request.user)
    if request.method == "GET":
        return Response([{
            "id": str(sensor.pk), "name": sensor.name, "active": sensor.active,
            "last_seen_at": sensor.last_seen_at.isoformat() if sensor.last_seen_at else None,
            "created_at": sensor.created_at.isoformat(),
        } for sensor in queryset])
    name = request.data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
        return Response({"detail": "Sensor name is required and must be 120 characters or fewer."}, status=400)
    token = secrets.token_urlsafe(32)
    sensor = NetworkSensor.objects.create(
        owner=request.user, name=name.strip(),
        token_sha256=hashlib.sha256(token.encode("utf-8")).hexdigest(),
    )
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.CREATE,
        entity_type="NetworkSensor", entity_id=str(sensor.pk),
        summary=f"Registered network sensor: {sensor.name}",
        metadata={"active": sensor.active},
    )
    return Response({
        "id": str(sensor.pk), "name": sensor.name, "active": sensor.active,
        "created_at": sensor.created_at.isoformat(), "sensor_token": token,
        "token_notice": "Copy this token now. It is stored only as a SHA-256 hash and cannot be shown again.",
    }, status=201)


@api_view(["PATCH"])
@permission_classes([IsAnalystOrAdmin])
def update_network_sensor(request, sensor_id):
    is_admin = request.user.is_staff or request.user.is_superuser or request.user.groups.filter(name="Administrator").exists()
    sensor_query = NetworkSensor.objects.filter(pk=sensor_id)
    if not is_admin:
        sensor_query = sensor_query.filter(owner=request.user)
    sensor = sensor_query.first()
    if sensor is None:
        return Response({"detail": "Sensor not found."}, status=404)
    if request.data.get("active") is not False:
        return Response({"detail": "Only explicit deactivation is supported. Register a new sensor to issue a replacement token."}, status=400)
    sensor.active = False
    sensor.save(update_fields=["active", "updated_at"])
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.STATUS_CHANGE,
        entity_type="NetworkSensor", entity_id=str(sensor.pk),
        summary=f"Deactivated network sensor: {sensor.name}",
        metadata={"active": False},
    )
    return Response({"id": str(sensor.pk), "name": sensor.name, "active": sensor.active})


@api_view(["GET", "POST"])
@permission_classes([IsAnalystOrAdmin])
def live_threat_findings(request):
    is_admin = request.user.is_staff or request.user.is_superuser or request.user.groups.filter(name="Administrator").exists()
    findings = LiveThreatFinding.objects.select_related("sensor", "event")
    if not is_admin:
        findings = findings.filter(sensor__owner=request.user)
    if request.method == "GET":
        rows = []
        for finding in findings.select_related("investigation")[:500]:
            investigation = getattr(finding, "investigation", None)
            rows.append({
                "id": str(finding.pk), "sensor": finding.sensor.name, "event_id": finding.event.event_id,
                "title": finding.title, "rule_id": finding.rule_id, "severity": finding.severity,
                "status": finding.status, "explanation": finding.explanation,
                "created_at": finding.created_at.isoformat(),
                "investigation": ({
                    "id": str(investigation.pk), "outcome": investigation.outcome,
                    "notes": investigation.notes, "evidence": investigation.evidence,
                } if investigation else None),
            })
        return Response(rows)
    finding_query = LiveThreatFinding.objects.filter(pk=request.data.get("finding"))
    if not is_admin:
        finding_query = finding_query.filter(sensor__owner=request.user)
    finding = finding_query.first()
    if finding is None:
        return Response({"detail": "A valid live finding is required."}, status=400)
    investigation, created = LiveThreatInvestigation.objects.get_or_create(
        finding=finding,
        defaults={"assigned_to": request.user, "notes": str(request.data.get("notes", ""))[:10000]},
    )
    if not created:
        return Response({"detail": "An investigation already exists.", "id": str(investigation.pk)}, status=409)
    finding.status = LiveThreatFinding.Status.INVESTIGATING
    finding.save(update_fields=["status", "updated_at"])
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.CREATE,
        entity_type="LiveThreatInvestigation", entity_id=str(investigation.pk),
        summary="Opened investigation for live sensor finding",
        metadata={"finding_id": str(finding.pk), "sensor_id": str(finding.sensor_id)},
    )
    return Response({"id": str(investigation.pk), "finding": str(finding.pk),
                     "outcome": investigation.outcome, "notes": investigation.notes}, status=201)


@api_view(["PATCH"])
@permission_classes([IsAnalystOrAdmin])
def update_live_investigation(request, investigation_id):
    investigation_query = LiveThreatInvestigation.objects.select_related("finding", "finding__sensor").filter(pk=investigation_id)
    is_admin = request.user.is_staff or request.user.is_superuser or request.user.groups.filter(name="Administrator").exists()
    if not is_admin:
        investigation_query = investigation_query.filter(finding__sensor__owner=request.user)
    investigation = investigation_query.first()
    if investigation is None:
        return Response({"detail": "Investigation not found."}, status=404)
    notes = request.data.get("notes")
    outcome = request.data.get("outcome")
    if notes is not None:
        if not isinstance(notes, str) or len(notes) > 10000:
            return Response({"detail": "notes must be text up to 10,000 characters."}, status=400)
        investigation.notes = notes
    if outcome is not None:
        allowed = {v for v, _ in LiveThreatInvestigation.Outcome.choices}
        if outcome not in allowed:
            return Response({"detail": "Invalid outcome."}, status=400)
        investigation.outcome = outcome
        if outcome == "true_positive":
            investigation.finding.status = LiveThreatFinding.Status.RESOLVED
        elif outcome == "false_positive":
            investigation.finding.status = LiveThreatFinding.Status.FALSE_POSITIVE
        investigation.finding.save(update_fields=["status", "updated_at"])
    evidence = request.data.get("evidence")
    if evidence is not None:
        if not isinstance(evidence, list) or len(evidence) > 50 or any(not isinstance(x, dict) for x in evidence):
            return Response({"detail": "evidence must be a list of at most 50 objects."}, status=400)
        investigation.evidence = evidence
    investigation.save()
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.UPDATE,
        entity_type="LiveThreatInvestigation", entity_id=str(investigation.pk),
        summary="Updated live threat investigation",
        metadata={"finding_id": str(investigation.finding_id), "outcome": investigation.outcome},
    )
    return Response({"id": str(investigation.pk), "finding": str(investigation.finding_id),
                     "outcome": investigation.outcome, "notes": investigation.notes,
                     "evidence": investigation.evidence})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AnonRateThrottle])
def ingest_live_telemetry(request):
    """Accept bounded, authenticated flow batches from registered network sensors."""
    supplied = request.headers.get("X-Sentinel-Sensor-Token", "")
    if not supplied or len(supplied) > 256:
        return Response({"detail": "A valid sensor token is required."}, status=401)
    token_hash = hashlib.sha256(supplied.encode("utf-8")).hexdigest()
    sensor = NetworkSensor.objects.filter(token_sha256=token_hash, active=True).first()
    if sensor is None or not hmac.compare_digest(sensor.token_sha256, token_hash):
        return Response({"detail": "A valid sensor token is required."}, status=401)

    events = request.data.get("events") if isinstance(request.data, dict) else None
    if not isinstance(events, list) or not events or len(events) > 200:
        return Response({"detail": "Submit between 1 and 200 flow events per batch."}, status=400)

    accepted = 0
    duplicates = 0
    errors = []
    with transaction.atomic():
        for index, item in enumerate(events):
            if not isinstance(item, dict):
                errors.append({"index": index, "detail": "Each event must be an object."})
                continue
            event_id = str(item.get("event_id", "")).strip()
            observed = parse_datetime(str(item.get("observed_at", "")))
            if not event_id or len(event_id) > 128 or observed is None:
                errors.append({"index": index, "detail": "event_id and ISO-8601 observed_at are required."})
                continue
            try:
                source_ip = item.get("source_ip") or None
                destination_ip = item.get("destination_ip") or None
                source_port = item.get("source_port")
                destination_port = item.get("destination_port")
                for port in (source_port, destination_port):
                    if port is not None and (isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535):
                        raise ValueError("Ports must be integers from 0 to 65535.")
                if source_ip:
                    import ipaddress
                    ipaddress.ip_address(source_ip)
                if destination_ip:
                    import ipaddress
                    ipaddress.ip_address(destination_ip)
                payload = item.get("payload", {})
                if not isinstance(payload, dict) or len(str(payload)) > 12000:
                    raise ValueError("payload must be an object no larger than 12 KB.")
                _, created = LiveTelemetryEvent.objects.get_or_create(
                    sensor=sensor,
                    event_id=event_id,
                    defaults={
                        "observed_at": observed,
                        "event_type": str(item.get("event_type", "network_flow"))[:40],
                        "source_ip": source_ip,
                        "destination_ip": destination_ip,
                        "source_port": source_port,
                        "destination_port": destination_port,
                        "protocol": str(item.get("protocol", ""))[:24],
                        "payload": payload,
                    },
                )
                accepted += int(created)
                duplicates += int(not created)
                if created:
                    stored_event = LiveTelemetryEvent.objects.get(sensor=sensor, event_id=event_id)
                    classify_live_event(stored_event)
            except (ValueError, TypeError) as exc:
                errors.append({"index": index, "detail": str(exc)})
        sensor.last_seen_at = timezone.now()
        sensor.save(update_fields=["last_seen_at", "updated_at"])
    return Response({
        "sensor_id": str(sensor.pk),
        "accepted": accepted,
        "duplicates": duplicates,
        "rejected": len(errors),
        "errors": errors[:20],
        "processing": "ingested_and_rule_triaged",
        "note": "Explicit Suricata IDS alerts create explainable findings. Other flows are stored without being labelled malicious; SentinelAI does not block traffic.",
    }, status=202 if accepted or duplicates else 400)

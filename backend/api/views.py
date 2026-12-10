from pathlib import Path
import hashlib
import logging

from vercel.blob import sync as blob_storage

from django.conf import settings
from django.http import FileResponse
from django.db.models import Q
from django.db import connections
from django.db.utils import OperationalError
from django.contrib.auth import authenticate, login, logout
from django.contrib.sessions.models import Session
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .dataset_validation import DatasetUploadError, inspect_uploaded_csv
from .evidence_scanning import scan_evidence_file
from .notifications import notify_user
from .workspace_models import ResearchProject, ProjectMembership, WorkspaceMembership
from .models import Alert, AuditEvent, CaseEvent, CrossDatasetEvaluation, DatasetRecord, DetectionRun, EvidenceAttachment, Investigation, InvestigationEvent, SecurityCase, UserNotification
from .permissions import (
    IsAdministrator,
    IsAnalystOrAdmin,
    IsAnalystOrAdminOrReadOnlyResearch,
    HasResearcherEntitlement,
    IsResearchRole,
    RESEARCH_GROUPS,
)
from .serializers import (
    AlertSerializer,
    CaseEventSerializer,
    EvidenceAttachmentSerializer,
    SecurityCaseSerializer,
    UserNotificationSerializer,
    CrossDatasetEvaluationSerializer,
    AuditEventSerializer,
    DatasetRecordSerializer,
    DetectionRunSerializer,
    InvestigationSerializer,
    InvestigationEventSerializer,
)


logger = logging.getLogger(__name__)


def _resolve_project_scope(request):
    project_id = request.data.get("project")
    if not project_id:
        return None, None
    project = ResearchProject.objects.filter(pk=project_id).select_related("workspace").first()
    if not project:
        return None, Response({"detail": "Research project was not found."}, status=status.HTTP_404_NOT_FOUND)
    user = request.user
    is_admin = user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()
    project_member = ProjectMembership.objects.filter(project=project, user=user, role__in=["manager", "analyst", "researcher"]).exists()
    workspace_member = bool(project.workspace_id and WorkspaceMembership.objects.filter(workspace_id=project.workspace_id, user=user, role__in=["owner", "admin", "analyst", "researcher"]).exists())
    if not (is_admin or project.owner_id == user.pk or project_member or workspace_member):
        return None, Response({"detail": "You need project manager, analyst or researcher access to register data in this project."}, status=status.HTTP_403_FORBIDDEN)
    return project, None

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
    return Response({
        "status": "ok",
        "service": "SentinelAI API",
        "database": "connected",
        "message": "API and PostgreSQL connection are available. Queued research runs are processed by the separate ML worker command.",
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


def _security_fingerprint(value):
    import hmac
    raw = str(value or "unknown").encode("utf-8", "replace")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), raw, hashlib.sha256).hexdigest()


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([LoginRateThrottle])
@csrf_protect
def session_login(request):
    username = str(request.data.get("username", "")).strip()
    password = request.data.get("password", "")
    if not username or not isinstance(password, str) or not password:
        return Response(
            {"detail": "Username and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    ip_fingerprint = _security_fingerprint(request.META.get("REMOTE_ADDR", "unknown"))
    account_fingerprint = _security_fingerprint(username.casefold())
    user_agent_fingerprint = _security_fingerprint(request.META.get("HTTP_USER_AGENT", "unknown"))
    user = authenticate(request, username=username, password=password)
    if user is None:
        AuditEvent.objects.create(
            actor=None, action=AuditEvent.Action.UPDATE,
            entity_type="Authentication", entity_id=account_fingerprint[:64],
            summary="Failed sign-in attempt",
            metadata={
                "account_fingerprint": account_fingerprint,
                "ip_fingerprint": ip_fingerprint,
                "user_agent_fingerprint": user_agent_fingerprint,
            },
        )
        return Response(
            {"detail": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    if not (
        user.is_staff
        or user.is_superuser
        or user.groups.filter(name__in=RESEARCH_GROUPS).exists()
    ):
        AuditEvent.objects.create(
            actor=user, action=AuditEvent.Action.UPDATE,
            entity_type="Authentication", entity_id=str(user.pk),
            summary="Sign-in denied: missing SentinelAI role",
            metadata={"ip_fingerprint": ip_fingerprint},
        )
        return Response(
            {"detail": "Your account does not have a SentinelAI workspace role."},
            status=status.HTTP_403_FORBIDDEN,
        )
    previous = AuditEvent.objects.filter(
        actor=user, entity_type="Authentication", summary="Successful sign-in"
    ).order_by("-created_at").first()
    login(request, user)
    AuditEvent.objects.create(
        actor=user, action=AuditEvent.Action.UPDATE,
        entity_type="Authentication", entity_id=str(user.pk),
        summary="Successful sign-in",
        metadata={
            "ip_fingerprint": ip_fingerprint,
            "user_agent_fingerprint": user_agent_fingerprint,
        },
    )
    if previous and previous.metadata.get("ip_fingerprint") not in (None, ip_fingerprint):
        AuditEvent.objects.create(
            actor=user, action=AuditEvent.Action.UPDATE,
            entity_type="AccountSecurity", entity_id=str(user.pk),
            summary="Sign-in from a new network location",
            metadata={"previous_ip_fingerprint": previous.metadata.get("ip_fingerprint"),
                      "current_ip_fingerprint": ip_fingerprint},
        )
        notify_user(
            user, category=UserNotification.Category.SECURITY,
            title="New sign-in location detected",
            message="Your SentinelAI account was accessed from a network location not seen in the previous successful sign-in. Review your active sessions if this was not you.",
            action_url="/account-security",
        )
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


def _active_sessions_for_user(user, current_session_key=None):
    active = []
    sessions = Session.objects.filter(expire_date__gt=timezone.now()).iterator()
    for session in sessions:
        try:
            data = session.get_decoded()
        except Exception:
            continue
        if str(data.get("_auth_user_id", "")) != str(user.pk):
            continue
        identifier = hashlib.sha256(session.session_key.encode("utf-8")).hexdigest()
        active.append({
            "id": identifier,
            "is_current": session.session_key == current_session_key,
            "expires_at": session.expire_date,
        })
    return active


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def list_user_sessions(request):
    return Response({
        "sessions": _active_sessions_for_user(
            request.user, getattr(request.session, "session_key", None)
        )
    })


@api_view(["DELETE"])
@permission_classes([permissions.IsAuthenticated])
def revoke_user_session(request, session_id):
    if len(session_id) != 64:
        return Response({"detail": "Session was not found."}, status=status.HTTP_404_NOT_FOUND)
    for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
        identifier = hashlib.sha256(session.session_key.encode("utf-8")).hexdigest()
        if identifier != session_id:
            continue
        try:
            data = session.get_decoded()
        except Exception:
            continue
        if str(data.get("_auth_user_id", "")) != str(request.user.pk):
            continue
        session.delete()
        AuditEvent.objects.create(
            actor=request.user,
            action=AuditEvent.Action.UPDATE,
            entity_type="UserSession",
            entity_id=identifier,
            summary="Revoked an authenticated session",
        )
        notify_user(
            request.user,
            category=UserNotification.Category.SECURITY,
            title="Sign-in session revoked",
            message="An authenticated session was revoked from your account.",
            action_url="/account-security",
        )
        if session.session_key == getattr(request.session, "session_key", None):
            logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response({"detail": "Session was not found."}, status=status.HTTP_404_NOT_FOUND)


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
        return self.queryset.filter(
            Q(created_by=user) | Q(project__owner=user) |
            Q(project__memberships__user=user) | Q(project__workspace__memberships__user=user)
        ).distinct()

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
        notify_user(
            dataset.created_by, category=UserNotification.Category.DATASET,
            title="Dataset research review approved",
            message=f"Dataset {dataset.name} has passed human research approval.",
            action_url="/datasets",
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
        notify_user(
            dataset.created_by, category=UserNotification.Category.DATASET,
            title="Dataset research review decision",
            message=f"Dataset {dataset.name} was not approved. Review the administrator's feedback.",
            action_url="/datasets",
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
        project, project_error = _resolve_project_scope(request)
        if project_error:
            return project_error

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
            project=project,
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
        project, project_error = _resolve_project_scope(request)
        if project_error:
            return project_error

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
            project=project,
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
        return self.queryset.filter(
            Q(created_by=user) | Q(dataset__project__owner=user) |
            Q(dataset__project__memberships__user=user) |
            Q(dataset__project__workspace__memberships__user=user)
        ).distinct()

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
        return self.queryset.filter(
            Q(detection_run__created_by=user) |
            Q(detection_run__dataset__project__owner=user) |
            Q(detection_run__dataset__project__memberships__user=user) |
            Q(detection_run__dataset__project__workspace__memberships__user=user)
        ).distinct()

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
        return self.queryset.filter(
            Q(alert__detection_run__created_by=user) | Q(assigned_to=user) |
            Q(alert__detection_run__dataset__project__owner=user) |
            Q(alert__detection_run__dataset__project__memberships__user=user) |
            Q(alert__detection_run__dataset__project__workspace__memberships__user=user)
        ).distinct()

    def perform_create(self, serializer):
        instance = serializer.save()
        InvestigationEvent.objects.create(
            investigation=instance, actor=self.request.user,
            event_type=InvestigationEvent.EventType.CREATED,
            message="Investigation opened.",
        )
        if instance.notes.strip():
            InvestigationEvent.objects.create(
                investigation=instance, actor=self.request.user,
                event_type=InvestigationEvent.EventType.NOTE,
                message=instance.notes.strip()[:5000],
            )
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Opened investigation for alert {instance.alert_id}",
        )

    def perform_update(self, serializer):
        previous = self.get_object()
        previous_status = previous.status
        previous_assignee_id = previous.assigned_to_id
        instance = serializer.save()
        action = (
            AuditEvent.Action.STATUS_CHANGE
            if previous_status != instance.status else AuditEvent.Action.UPDATE
        )
        if previous_status != instance.status:
            InvestigationEvent.objects.create(
                investigation=instance, actor=self.request.user,
                event_type=InvestigationEvent.EventType.STATUS_CHANGED,
                message=f"Status changed from {previous_status} to {instance.status}.",
                metadata={"previous_status": previous_status, "status": instance.status},
            )
            notify_user(
                instance.alert.detection_run.created_by,
                category=UserNotification.Category.CASE,
                title="Investigation status changed",
                message=f"Investigation {str(instance.pk)[:8]} is now {instance.status}.",
                action_url="/investigations",
            )
        if previous_assignee_id != instance.assigned_to_id:
            InvestigationEvent.objects.create(
                investigation=instance, actor=self.request.user,
                event_type=InvestigationEvent.EventType.ASSIGNMENT_CHANGED,
                message="Investigation assignment changed.",
                metadata={"previous_assignee_id": previous_assignee_id, "assignee_id": instance.assigned_to_id},
            )
            if instance.assigned_to_id and instance.assigned_to_id != self.request.user.pk:
                notify_user(
                    instance.assigned_to,
                    category=UserNotification.Category.CASE,
                    title="Investigation assigned to you",
                    message=f"Investigation {str(instance.pk)[:8]} has been assigned to you.",
                    action_url="/investigations",
                )
        record_audit(
            self.request, action=action, instance=instance,
            summary=f"Updated investigation {instance.pk}",
            metadata={"previous_status": previous_status, "status": instance.status},
        )


class InvestigationEventViewSet(viewsets.ModelViewSet):
    serializer_class = InvestigationEventSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = InvestigationEvent.objects.select_related(
        "investigation", "investigation__alert", "investigation__alert__detection_run", "actor"
    ).all()
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(
            Q(investigation__alert__detection_run__created_by=user) |
            Q(investigation__assigned_to=user) |
            Q(investigation__alert__detection_run__dataset__project__owner=user) |
            Q(investigation__alert__detection_run__dataset__project__memberships__user=user) |
            Q(investigation__alert__detection_run__dataset__project__workspace__memberships__user=user)
        ).distinct()

    def perform_create(self, serializer):
        event = serializer.save(
            actor=self.request.user,
            event_type=InvestigationEvent.EventType.NOTE,
            message=serializer.validated_data["message"],
        )
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=event,
            summary=f"Added investigation timeline note {event.pk}",
            metadata={"investigation_id": str(event.investigation_id)},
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
    """Create a least-privilege account; optionally require verified email before sign-in."""
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Group
    from django.contrib.auth.password_validation import validate_password
    from django.contrib.auth.tokens import default_token_generator
    from django.core.exceptions import ValidationError
    from django.core.mail import send_mail
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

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
    require_verification = settings.REQUIRE_EMAIL_VERIFICATION
    try:
        user = User.objects.create_user(
            username=username, email=email, password=password,
            is_active=not require_verification,
        )
        evaluator_group, _ = Group.objects.get_or_create(name="Research Evaluator")
        user.groups.add(evaluator_group)
        if require_verification:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            verification_url = (
                f"{settings.FRONTEND_BASE_URL}/?email-verification=1"
                f"&uid={uid}&token={token}"
            )
            send_mail(
                "Verify your SentinelAI email address",
                (
                    f"Hello {user.get_username()},\n\n"
                    "Verify your email address to activate your SentinelAI account. "
                    "This link is time-limited and can only be used once.\n\n"
                    f"{verification_url}\n\n"
                    "If you did not create this account, you can ignore this email."
                ),
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
    except Exception:
        if "user" in locals():
            user.delete()
        logger.exception("SentinelAI account creation or verification delivery failed")
        return Response(
            {"detail": "Account creation or verification delivery is temporarily unavailable. Please try again later."},
            status=503,
        )
    return Response({
        "created": True,
        "verification_required": require_verification,
        "detail": (
            "Check your email and verify your address before signing in."
            if require_verification else
            "Your SentinelAI account has been created. Sign in to continue."
        ),
        "username": user.get_username(),
        "roles": ["Research Evaluator"],
    }, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AnonRateThrottle])
@csrf_protect
def verify_email(request):
    """Activate an account using its time-limited, single-use email token."""
    from django.contrib.auth import get_user_model
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_str
    from django.utils.http import urlsafe_base64_decode

    uid = str(request.data.get("uid", "")).strip()
    token = str(request.data.get("token", "")).strip()
    if not uid or not token:
        return Response({"detail": "The verification link is incomplete."}, status=400)
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = get_user_model().objects.get(pk=user_id)
    except (ValueError, TypeError, OverflowError, get_user_model().DoesNotExist):
        return Response({"detail": "This verification link is invalid or has expired."}, status=400)
    if user.is_active:
        return Response({"verified": True, "detail": "This email address is already verified."})
    if not default_token_generator.check_token(user, token):
        return Response({"detail": "This verification link is invalid or has expired."}, status=400)
    user.is_active = True
    user.save(update_fields=["is_active"])
    AuditEvent.objects.create(
        actor=user, action=AuditEvent.Action.UPDATE,
        entity_type="AccountSecurity", entity_id=str(user.pk),
        summary="Email address verified",
    )
    return Response({"verified": True, "detail": "Email verified. You can now sign in."})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AnonRateThrottle])
@csrf_protect
def resend_email_verification(request):
    """Resend verification without revealing whether an account exists."""
    from django.contrib.auth import get_user_model
    from django.contrib.auth.tokens import default_token_generator
    from django.core.mail import send_mail
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    email = str(request.data.get("email", "")).strip().lower()
    generic = {"detail": "If an unverified account uses that email, a verification link will be sent."}
    if not email or len(email) > 254:
        return Response(generic)
    user = get_user_model().objects.filter(email__iexact=email, is_active=False).first()
    if not user:
        return Response(generic)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    verification_url = (
        f"{settings.FRONTEND_BASE_URL}/?email-verification=1"
        f"&uid={uid}&token={token}"
    )
    try:
        send_mail(
            "Verify your SentinelAI email address",
            f"Verify your account using this time-limited link:\n\n{verification_url}",
            settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False,
        )
    except Exception:
        logger.exception("SentinelAI verification email delivery failed")
        return Response({"detail": "Email delivery is temporarily unavailable. Please try again later."}, status=503)
    return Response(generic)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AnonRateThrottle])
@csrf_protect
def request_password_reset(request):
    """Send a time-limited, single-use password reset link without revealing account existence."""
    from django.contrib.auth import get_user_model
    from django.contrib.auth.tokens import default_token_generator
    from django.core.mail import send_mail
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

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
                settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False,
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


class CrossDatasetEvaluationViewSet(viewsets.ModelViewSet):
    """Queue and inspect evaluations trained on one dataset and tested on another."""

    serializer_class = CrossDatasetEvaluationSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = CrossDatasetEvaluation.objects.select_related(
        "source_dataset", "target_dataset", "created_by"
    ).all()
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        result = [permission() for permission in self.permission_classes]
        if self.request.method == "POST":
            result.append(HasResearcherEntitlement())
        return result

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(
            Q(created_by=user) |
            Q(source_dataset__project__owner=user) | Q(source_dataset__project__memberships__user=user) |
            Q(source_dataset__project__workspace__memberships__user=user) |
            Q(target_dataset__project__owner=user) | Q(target_dataset__project__memberships__user=user) |
            Q(target_dataset__project__workspace__memberships__user=user)
        ).distinct()

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        notify_user(
            instance.created_by,
            category=UserNotification.Category.RESEARCH,
            title="Cross-dataset evaluation queued",
            message=f"Evaluation {str(instance.pk)[:8]} is queued for worker processing.",
            action_url="/cross-dataset-evaluation",
        )
        record_audit(
            self.request,
            action=AuditEvent.Action.CREATE,
            instance=instance,
            summary=(
                f"Queued cross-dataset evaluation: "
                f"{instance.source_dataset.name} → {instance.target_dataset.name}"
            ),
            metadata={
                "source_dataset_id": str(instance.source_dataset_id),
                "target_dataset_id": str(instance.target_dataset_id),
                "model_version": instance.model_version,
                "protocol": "strict_same_schema_same_target_labels",
            },
        )


class SecurityCaseViewSet(viewsets.ModelViewSet):
    serializer_class = SecurityCaseSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = SecurityCase.objects.select_related(
        "created_by", "assigned_to"
    ).prefetch_related("alerts").all()
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(
            Q(created_by=user) | Q(assigned_to=user) | Q(project__owner=user) |
            Q(project__memberships__user=user) | Q(project__workspace__memberships__user=user)
        ).distinct()

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        CaseEvent.objects.create(
            case=instance, actor=self.request.user,
            event_type=CaseEvent.EventType.CREATED,
            message=f"Case opened: {instance.title}",
            metadata={"case_reference": str(instance.case_reference)},
        )
        notify_user(
            instance.created_by,
            category=UserNotification.Category.CASE,
            title="Case opened",
            message=f"Case {instance.case_reference} was created.",
            action_url="/cases",
        )
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Opened case {instance.case_reference}",
            metadata={"alert_ids": [str(value) for value in instance.alerts.values_list("id", flat=True)]},
        )

    def perform_update(self, serializer):
        previous = self.get_object()
        previous_status = previous.status
        previous_outcome = previous.outcome
        previous_resolution = previous.resolution_notes
        previous_assignee_id = previous.assigned_to_id
        instance = serializer.save()
        if previous_status != instance.status:
            CaseEvent.objects.create(
                case=instance, actor=self.request.user,
                event_type=CaseEvent.EventType.STATUS_CHANGED,
                message=f"Status changed from {previous_status} to {instance.status}.",
                metadata={"previous_status": previous_status, "status": instance.status},
            )
            notify_user(
                instance.created_by,
                category=UserNotification.Category.CASE,
                title="Case status changed",
                message=f"Case {instance.case_reference} is now {instance.status}.",
                action_url="/cases",
            )
        if previous_outcome != instance.outcome:
            CaseEvent.objects.create(
                case=instance, actor=self.request.user,
                event_type=CaseEvent.EventType.OUTCOME_CHANGED,
                message=f"Outcome changed from {previous_outcome} to {instance.outcome}.",
                metadata={"previous_outcome": previous_outcome, "outcome": instance.outcome},
            )
        if previous_resolution != instance.resolution_notes:
            CaseEvent.objects.create(
                case=instance, actor=self.request.user,
                event_type=CaseEvent.EventType.RESOLUTION_UPDATED,
                message="Case resolution notes were updated.",
                metadata={"resolution_notes_changed": True},
            )
        if previous_assignee_id != instance.assigned_to_id:
            CaseEvent.objects.create(
                case=instance, actor=self.request.user,
                event_type=CaseEvent.EventType.ASSIGNMENT_CHANGED,
                message="Case assignment changed.",
                metadata={"previous_assignee_id": previous_assignee_id, "assignee_id": instance.assigned_to_id},
            )
            if instance.assigned_to_id and instance.assigned_to_id != self.request.user.pk:
                notify_user(
                    instance.assigned_to,
                    category=UserNotification.Category.CASE,
                    title="Case assigned to you",
                    message=f"Case {instance.case_reference} has been assigned to you.",
                    action_url="/cases",
                )
        record_audit(
            self.request, action=(
                AuditEvent.Action.STATUS_CHANGE if previous_status != instance.status
                else AuditEvent.Action.UPDATE
            ),
            instance=instance, summary=f"Updated case {instance.case_reference}",
            metadata={"previous_status": previous_status, "status": instance.status},
        )


class CaseEventViewSet(viewsets.ModelViewSet):
    serializer_class = CaseEventSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = CaseEvent.objects.select_related("case", "case__created_by", "actor").all()
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(
            Q(case__created_by=user) | Q(case__assigned_to=user) |
            Q(case__project__owner=user) | Q(case__project__memberships__user=user) |
            Q(case__project__workspace__memberships__user=user)
        ).distinct()

    def perform_create(self, serializer):
        instance = serializer.save(
            actor=self.request.user, event_type=CaseEvent.EventType.NOTE
        )
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Added note to case {instance.case.case_reference}",
        )


class EvidenceAttachmentViewSet(viewsets.ModelViewSet):
    serializer_class = EvidenceAttachmentSerializer
    permission_classes = [IsAnalystOrAdminOrReadOnlyResearch]
    queryset = EvidenceAttachment.objects.select_related(
        "case", "case__created_by", "case__assigned_to", "uploaded_by"
    ).all()
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists():
            return self.queryset
        return self.queryset.filter(
            Q(case__created_by=user) | Q(case__assigned_to=user) |
            Q(case__project__owner=user) | Q(case__project__memberships__user=user) |
            Q(case__project__workspace__memberships__user=user)
        ).distinct()

    def perform_create(self, serializer):
        uploaded = self.request.FILES["file"]
        digest = hashlib.sha256()
        for chunk in uploaded.chunks():
            digest.update(chunk)
        uploaded.seek(0)
        file_name = Path(uploaded.name.replace("\\", "/")).name[:255]
        content_type = (uploaded.content_type or "application/octet-stream")[:100]
        instance = serializer.save(
            uploaded_by=self.request.user,
            file_name=file_name,
            content_type=content_type,
            file_size=uploaded.size,
            sha256=digest.hexdigest(),
        )
        try:
            instance.file.open("rb")
            scan_status, scan_engine, scan_detail = scan_evidence_file(instance.file)
        except Exception:
            scan_status, scan_engine, scan_detail = (
                EvidenceAttachment.ScanStatus.ERROR, "", "Evidence scan could not be completed."
            )
        finally:
            try:
                instance.file.close()
            except Exception:
                pass
        instance.scan_status = scan_status
        instance.scan_engine = scan_engine
        instance.scan_detail = scan_detail[:255]
        instance.scanned_at = timezone.now() if scan_status in {
            EvidenceAttachment.ScanStatus.CLEAN,
            EvidenceAttachment.ScanStatus.INFECTED,
            EvidenceAttachment.ScanStatus.ERROR,
        } else None
        instance.save(update_fields=["scan_status", "scan_engine", "scan_detail", "scanned_at"])
        if instance.case.created_by_id != self.request.user.pk:
            notify_user(
                instance.case.created_by,
                category=UserNotification.Category.CASE,
                title="New case evidence",
                message=f"Evidence was added to case {instance.case.case_reference}.",
                action_url="/cases",
            )
        CaseEvent.objects.create(
            case=instance.case, actor=self.request.user,
            event_type=CaseEvent.EventType.EVIDENCE_ADDED,
            message=f"Evidence attached: {instance.file_name}",
            metadata={
                "evidence_id": str(instance.pk),
                "sha256": instance.sha256,
                "file_size": instance.file_size,
                "content_type": instance.content_type,
            },
        )
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Attached evidence to case {instance.case.case_reference}",
            metadata={"case_id": str(instance.case_id), "sha256": instance.sha256},
        )

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        attachment = self.get_object()
        if attachment.purged_at is not None or not attachment.file:
            return Response(
                {"detail": "This evidence file has been purged under its retention policy; its audit metadata is retained."},
                status=status.HTTP_410_GONE,
            )
        if attachment.scan_status != EvidenceAttachment.ScanStatus.CLEAN:
            return Response(
                {
                    "detail": "Evidence downloads are blocked until a configured malware scanner confirms the file is clean.",
                    "scan_status": attachment.scan_status,
                },
                status=status.HTTP_423_LOCKED,
            )
        try:
            stored_file = attachment.file.open("rb")
        except Exception:
            return Response(
                {"detail": "The private evidence file is temporarily unavailable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        response = FileResponse(
            stored_file,
            as_attachment=True,
            filename=attachment.file_name,
            content_type=attachment.content_type or "application/octet-stream",
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        return response


class UserNotificationViewSet(viewsets.ModelViewSet):
    serializer_class = UserNotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = UserNotification.objects.all()
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    def perform_update(self, serializer):
        was_read = self.get_object().is_read
        instance = serializer.save(
            read_at=timezone.now() if serializer.validated_data.get("is_read", was_read) else None
        )
        record_audit(
            self.request,
            action=AuditEvent.Action.UPDATE,
            instance=instance,
            summary="Updated notification read state",
            metadata={"is_read": instance.is_read},
        )

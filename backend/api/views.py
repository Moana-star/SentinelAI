from pathlib import Path
import os
import secrets
from io import StringIO

from vercel.blob import sync as blob_storage

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.management import call_command
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_exempt, csrf_protect, ensure_csrf_cookie
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from .dataset_validation import DatasetUploadError, inspect_uploaded_csv
from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation
from .permissions import IsAnalystOrAdmin, IsResearchRole, RESEARCH_GROUPS
from .serializers import (
    AlertSerializer,
    AuditEventSerializer,
    DatasetRecordSerializer,
    DetectionRunSerializer,
    InvestigationSerializer,
)


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def health_check(request):
    return Response({
        "status": "ok",
        "service": "SentinelAI API",
        "message": "API is running. Queued research runs are processed by the separate ML worker command.",
    })


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@csrf_exempt
def run_deployment_migrations(request):
    """One-time, bearer-protected deployment migration operation."""
    expected = os.environ.get("DJANGO_MIGRATION_TOKEN", "")
    supplied = request.headers.get("Authorization", "")
    if not expected or not secrets.compare_digest(supplied, f"Bearer {expected}"):
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
    output = StringIO()
    try:
        call_command("migrate", interactive=False, verbosity=1, stdout=output)
    except Exception:
        return Response(
            {"detail": "Database migration failed. Inspect deployment function logs."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response({"status": "migrations_applied", "output": output.getvalue()})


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


class DatasetRecordViewSet(viewsets.ModelViewSet):
    serializer_class = DatasetRecordSerializer
    permission_classes = [IsAnalystOrAdmin]
    queryset = DatasetRecord.objects.select_related("created_by").all()
    http_method_names = ["get", "post", "patch", "head", "options"]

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
        record_audit(
            request,
            action=AuditEvent.Action.CREATE,
            instance=dataset,
            summary=f"Registered private CSV upload: {dataset.name}",
            metadata={"file_size_bytes": metadata.size, "validation_state": "pending"},
        )
        return Response(self.get_serializer(dataset).data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        instance = serializer.save()
        record_audit(
            self.request, action=AuditEvent.Action.UPDATE, instance=instance,
            summary=f"Updated dataset: {instance.name}",
        )


class DetectionRunViewSet(viewsets.ModelViewSet):
    serializer_class = DetectionRunSerializer
    permission_classes = [IsAnalystOrAdmin]
    queryset = DetectionRun.objects.select_related("dataset", "created_by").all()
    http_method_names = ["get", "post", "head", "options"]

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Queued detection run using model {instance.model_version}",
        )


class AlertViewSet(viewsets.ModelViewSet):
    serializer_class = AlertSerializer
    permission_classes = [IsAnalystOrAdmin]
    queryset = Alert.objects.select_related("detection_run", "detection_run__dataset").all()
    http_method_names = ["get", "patch", "head", "options"]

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
    permission_classes = [IsAnalystOrAdmin]
    queryset = Investigation.objects.select_related("alert", "assigned_to").all()
    http_method_names = ["get", "post", "patch", "head", "options"]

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


@api_view(["GET"])
@permission_classes([IsResearchRole])
def overview(request):
    return Response({
        "datasets": DatasetRecord.objects.count(),
        "validated_datasets": DatasetRecord.objects.filter(
            status=DatasetRecord.Status.VALIDATED
        ).count(),
        "approved_datasets": DatasetRecord.objects.filter(
            status=DatasetRecord.Status.APPROVED
        ).count(),
        "detection_runs": DetectionRun.objects.count(),
        "active_runs": DetectionRun.objects.filter(
            status__in=[DetectionRun.Status.QUEUED, DetectionRun.Status.RUNNING]
        ).count(),
        "alerts": Alert.objects.count(),
        "open_alerts": Alert.objects.filter(
            status__in=[Alert.Status.NEW, Alert.Status.INVESTIGATING]
        ).count(),
        "critical_alerts": Alert.objects.filter(severity=Alert.Severity.CRITICAL).exclude(
            status__in=[Alert.Status.RESOLVED, Alert.Status.FALSE_POSITIVE]
        ).count(),
        "open_investigations": Investigation.objects.exclude(
            status=Investigation.Status.RESOLVED
        ).count(),
    })

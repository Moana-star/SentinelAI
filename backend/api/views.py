from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation
from .permissions import IsAnalystOrAdmin, IsResearchRole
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
        "message": "API is running. Detection execution is not connected yet.",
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

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Registered dataset: {instance.name}",
        )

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
    http_method_names = ["get", "post", "patch", "head", "options"]

    def perform_create(self, serializer):
        instance = serializer.save()
        record_audit(
            self.request, action=AuditEvent.Action.CREATE, instance=instance,
            summary=f"Created {instance.severity} alert: {instance.predicted_label}",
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

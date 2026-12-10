from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import AuditEvent
from .notifications import notify_user
from .permissions import HasResearcherEntitlement, IsResearchRole, RESEARCH_GROUPS
from .threat_intel import (
    ThreatIntelProviderError, ThreatIntelUnavailable,
    enrich_with_virustotal, validate_indicator,
)
from .workspace_models import (
    InstitutionWorkspace, WorkspaceMembership, ResearchProject,
    ProjectMembership, ThreatIntelligenceRecord,
)


def _admin(user):
    return user.is_staff or user.is_superuser or user.groups.filter(name="Administrator").exists()


def _workspace_ids(user):
    return WorkspaceMembership.objects.filter(user=user).values_list("workspace_id", flat=True)


class WorkspaceMembershipSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source="user.username")

    class Meta:
        model = WorkspaceMembership
        fields = ("id", "user", "username", "role", "created_at")
        read_only_fields = ("id", "username", "created_at")


class InstitutionWorkspaceSerializer(serializers.ModelSerializer):
    memberships = WorkspaceMembershipSerializer(many=True, read_only=True)
    owner_username = serializers.ReadOnlyField(source="owner.username")

    class Meta:
        model = InstitutionWorkspace
        fields = ("id", "name", "slug", "description", "owner", "owner_username", "memberships", "created_at", "updated_at")
        read_only_fields = ("id", "owner", "owner_username", "memberships", "created_at", "updated_at")

    def validate_slug(self, value):
        return value.lower().strip()


class ResearchProjectSerializer(serializers.ModelSerializer):
    owner_username = serializers.ReadOnlyField(source="owner.username")

    class Meta:
        model = ResearchProject
        fields = ("id", "workspace", "owner", "owner_username", "title", "slug", "description", "status", "created_at", "updated_at")
        read_only_fields = ("id", "owner", "owner_username", "created_at", "updated_at")

    def validate(self, attrs):
        request = self.context["request"]
        workspace = attrs.get("workspace", self.instance.workspace if self.instance else None)
        if workspace and not _admin(request.user) and not WorkspaceMembership.objects.filter(workspace=workspace, user=request.user, role__in=["owner", "admin", "researcher", "analyst"]).exists():
            raise serializers.ValidationError({"workspace": "You are not a member with project creation rights in this workspace."})
        return attrs


class ThreatIntelligenceRecordSerializer(serializers.ModelSerializer):
    created_by_username = serializers.ReadOnlyField(source="created_by.username")

    class Meta:
        model = ThreatIntelligenceRecord
        fields = ("id", "workspace", "created_by", "created_by_username", "indicator_type", "indicator", "provider", "source_url", "retrieved_at", "expires_at", "confidence", "verdict", "summary", "created_at")
        read_only_fields = fields


class InstitutionWorkspaceViewSet(viewsets.ModelViewSet):
    serializer_class = InstitutionWorkspaceSerializer
    permission_classes = [IsResearchRole]
    queryset = InstitutionWorkspace.objects.prefetch_related("memberships__user").all()

    def get_permissions(self):
        result = [permission() for permission in self.permission_classes]
        if self.request.method in ("POST", "PUT", "PATCH", "DELETE"):
            result.append(HasResearcherEntitlement())
        return result

    def get_queryset(self):
        if _admin(self.request.user):
            return self.queryset
        return self.queryset.filter(memberships__user=self.request.user).distinct()

    @transaction.atomic
    def perform_create(self, serializer):
        workspace = serializer.save(owner=self.request.user)
        WorkspaceMembership.objects.create(workspace=workspace, user=self.request.user, role=WorkspaceMembership.Role.OWNER)
        AuditEvent.objects.create(actor=self.request.user, action=AuditEvent.Action.CREATE, entity_type="InstitutionWorkspace", entity_id=str(workspace.pk), summary=f"Created workspace {workspace.name}")
    
    def perform_update(self, serializer):
        workspace = self.get_object()
        if not _admin(self.request.user) and not WorkspaceMembership.objects.filter(workspace=workspace, user=self.request.user, role__in=["owner", "admin"]).exists():
            raise PermissionDenied("Only workspace owners or administrators can change workspace settings.")
        serializer.save()

    def perform_destroy(self, instance):
        if not _admin(self.request.user) and instance.owner_id != self.request.user.pk:
            raise PermissionDenied("Only the workspace owner can delete this workspace.")
        if instance.projects.exists():
            raise serializers.ValidationError("Move or archive the workspace projects before deleting this workspace.")
        instance.delete()

    @action(detail=True, methods=["post"], url_path="members")
    def add_member(self, request, pk=None):
        workspace = self.get_object()
        if not _admin(request.user) and not WorkspaceMembership.objects.filter(
            workspace=workspace, user=request.user, role__in=["owner", "admin"]
        ).exists():
            raise PermissionDenied("Only workspace owners or administrators can manage membership.")
        user_lookup = str(request.data.get("username") or request.data.get("user") or "").strip()
        role = request.data.get("role", WorkspaceMembership.Role.VIEWER)
        allowed_roles = {WorkspaceMembership.Role.ADMIN, WorkspaceMembership.Role.ANALYST,
                         WorkspaceMembership.Role.RESEARCHER, WorkspaceMembership.Role.VIEWER}
        if role not in allowed_roles:
            return Response({"detail": "Choose a valid non-owner workspace role."}, status=status.HTTP_400_BAD_REQUEST)
        from django.contrib.auth import get_user_model
        users = get_user_model().objects.filter(is_active=True)
        member = users.filter(pk=user_lookup).first() if user_lookup.isdigit() else users.filter(username__iexact=user_lookup).first()
        if not member:
            return Response({"detail": "Active user was not found."}, status=status.HTTP_404_NOT_FOUND)
        if not (member.is_staff or member.is_superuser or member.groups.filter(name__in=RESEARCH_GROUPS).exists()):
            return Response({"detail": "The account must first be granted an authorised SentinelAI role."}, status=status.HTTP_400_BAD_REQUEST)
        membership, created = WorkspaceMembership.objects.update_or_create(
            workspace=workspace, user=member, defaults={"role": role}
        )
        AuditEvent.objects.create(
            actor=request.user, action=AuditEvent.Action.UPDATE,
            entity_type="WorkspaceMembership", entity_id=str(membership.pk),
            summary=f"Changed workspace membership for {member.get_username()}",
            metadata={"workspace_id": str(workspace.pk), "role": role},
        )
        return Response(WorkspaceMembershipSerializer(membership).data,
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class ResearchProjectViewSet(viewsets.ModelViewSet):
    permission_classes = [IsResearchRole]
    serializer_class = ResearchProjectSerializer
    queryset = ResearchProject.objects.select_related("workspace", "owner").all()

    def get_permissions(self):
        result = [permission() for permission in self.permission_classes]
        if self.request.method in ("POST", "PUT", "PATCH", "DELETE"):
            result.append(HasResearcherEntitlement())
        return result

    def get_queryset(self):
        user = self.request.user
        if _admin(user):
            return self.queryset
        return self.queryset.filter(
            models_q_project_access(user)
        ).distinct()

    def perform_create(self, serializer):
        project = serializer.save(owner=self.request.user)
        ProjectMembership.objects.get_or_create(project=project, user=self.request.user, defaults={"role": ProjectMembership.Role.MANAGER})
        AuditEvent.objects.create(actor=self.request.user, action=AuditEvent.Action.CREATE, entity_type="ResearchProject", entity_id=str(project.pk), summary=f"Created research project {project.title}")

    def perform_update(self, serializer):
        project = self.get_object()
        if not _admin(self.request.user) and project.owner_id != self.request.user.pk and not ProjectMembership.objects.filter(project=project, user=self.request.user, role=ProjectMembership.Role.MANAGER).exists():
            raise PermissionDenied("Project managers or owners are required to edit project settings.")
        serializer.save()

    @action(detail=True, methods=["post"], url_path="members")
    def add_member(self, request, pk=None):
        project = self.get_object()
        if not _admin(request.user) and project.owner_id != request.user.pk and not ProjectMembership.objects.filter(project=project, user=request.user, role=ProjectMembership.Role.MANAGER).exists():
            raise PermissionDenied("Only project managers can manage membership.")
        user_lookup = str(request.data.get("username") or request.data.get("user") or "").strip()
        role = request.data.get("role", ProjectMembership.Role.VIEWER)
        if role not in ProjectMembership.Role.values:
            return Response({"detail": "Invalid project role."}, status=status.HTTP_400_BAD_REQUEST)
        from django.contrib.auth import get_user_model
        users = get_user_model().objects.filter(is_active=True)
        member = users.filter(pk=user_lookup).first() if user_lookup.isdigit() else users.filter(username__iexact=user_lookup).first()
        if not member:
            return Response({"detail": "Active user was not found."}, status=status.HTTP_404_NOT_FOUND)
        if not (member.is_staff or member.is_superuser or member.groups.filter(name__in=RESEARCH_GROUPS).exists()):
            return Response({"detail": "The account must first be granted an authorised SentinelAI role."}, status=status.HTTP_400_BAD_REQUEST)
        membership, created = ProjectMembership.objects.update_or_create(project=project, user=member, defaults={"role": role})
        AuditEvent.objects.create(actor=request.user, action=AuditEvent.Action.UPDATE, entity_type="ProjectMembership", entity_id=str(membership.pk), summary=f"Changed project membership for {member.get_username()}", metadata={"project_id": str(project.pk), "role": role})
        return Response({"id": str(membership.pk), "user": member.pk, "username": member.get_username(), "role": membership.role}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


def models_q_project_access(user):
    from django.db.models import Q
    return Q(owner=user) | Q(memberships__user=user) | Q(workspace__memberships__user=user)


class ThreatIntelligenceViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsResearchRole]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "threat_intelligence"
    serializer_class = ThreatIntelligenceRecordSerializer
    queryset = ThreatIntelligenceRecord.objects.all()

    def get_permissions(self):
        result = [permission() for permission in self.permission_classes]
        if self.request.method == "POST":
            result.append(HasResearcherEntitlement())
        return result

    def get_queryset(self):
        user = self.request.user
        if _admin(user):
            return self.queryset
        return self.queryset.filter(
            models_q_threat_access(user)
        ).distinct()

    @action(detail=False, methods=["post"], url_path="enrich")
    def enrich(self, request):
        indicator_type = request.data.get("indicator_type")
        try:
            indicator = validate_indicator(indicator_type, request.data.get("indicator"))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        workspace_id = request.data.get("workspace")
        workspace = None
        if workspace_id:
            workspace = InstitutionWorkspace.objects.filter(pk=workspace_id).first()
            if not workspace or (not _admin(request.user) and not WorkspaceMembership.objects.filter(
                workspace=workspace, user=request.user,
                role__in=["owner", "admin", "analyst", "researcher"],
            ).exists()):
                return Response({"detail": "Workspace was not found or your role cannot enrich indicators there."}, status=status.HTTP_404_NOT_FOUND)
        try:
            result = enrich_with_virustotal(indicator_type, indicator)
        except ThreatIntelUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ThreatIntelProviderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        record = ThreatIntelligenceRecord.objects.create(
            workspace=workspace, created_by=request.user, indicator_type=indicator_type,
            indicator=indicator, provider="virustotal", source_url=result["source_url"],
            retrieved_at=timezone.now(), expires_at=timezone.now() + timedelta(hours=24),
            confidence=result["confidence"], verdict=result["verdict"], summary=result["summary"],
        )
        AuditEvent.objects.create(actor=request.user, action=AuditEvent.Action.CREATE, entity_type="ThreatIntelligenceRecord", entity_id=str(record.pk), summary="Performed opt-in threat-intelligence enrichment", metadata={"provider": "virustotal", "indicator_type": indicator_type})
        return Response(self.get_serializer(record).data, status=status.HTTP_201_CREATED)


def models_q_threat_access(user):
    from django.db.models import Q
    return Q(created_by=user) | Q(workspace__memberships__user=user)

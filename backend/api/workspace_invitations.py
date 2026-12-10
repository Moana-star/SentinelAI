"""Email-bound, single-use institutional workspace invitations."""

import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.core.mail import send_mail
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import AuditEvent
from .permissions import RESEARCH_GROUPS
from .workspace_models import InstitutionWorkspace, WorkspaceInvitation, WorkspaceMembership


def _can_manage(user, workspace):
    return (
        user.is_staff or user.is_superuser
        or user.groups.filter(name="Administrator").exists()
        or WorkspaceMembership.objects.filter(
            workspace=workspace, user=user, role__in=["owner", "admin"]
        ).exists()
    )


@api_view(["GET", "POST"])
@permission_classes([permissions.IsAuthenticated])
def workspace_invitations(request, workspace_id):
    workspace = InstitutionWorkspace.objects.filter(pk=workspace_id).first()
    if not workspace:
        return Response({"detail": "Workspace was not found."}, status=status.HTTP_404_NOT_FOUND)
    if not _can_manage(request.user, workspace):
        return Response({"detail": "Only workspace owners and administrators can manage invitations."}, status=status.HTTP_403_FORBIDDEN)

    if request.method == "GET":
        invitations = WorkspaceInvitation.objects.filter(
            workspace=workspace, accepted_at__isnull=True, revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).order_by("-created_at")
        return Response([{
            "id": str(item.pk), "email": item.email, "role": item.role,
            "expires_at": item.expires_at,
        } for item in invitations])

    email = str(request.data.get("email", "")).strip().lower()
    role = str(request.data.get("role", "viewer")).strip().lower()
    allowed_roles = {"admin", "analyst", "researcher", "viewer"}
    if not email or len(email) > 254 or "@" not in email:
        return Response({"email": "Enter a valid email address."}, status=status.HTTP_400_BAD_REQUEST)
    if role not in allowed_roles:
        return Response({"role": "Choose admin, analyst, researcher or viewer."}, status=status.HTTP_400_BAD_REQUEST)
    from django.contrib.auth import get_user_model
    existing = get_user_model().objects.filter(email__iexact=email, is_active=True).first()
    if existing and WorkspaceMembership.objects.filter(workspace=workspace, user=existing).exists():
        return Response({"detail": "This account is already a workspace member."}, status=status.HTTP_409_CONFLICT)

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    invitation = WorkspaceInvitation.objects.create(
        workspace=workspace, invited_by=request.user, email=email, role=role,
        token_hash=token_hash, expires_at=timezone.now() + timedelta(days=7),
    )
    invitation_url = f"{settings.FRONTEND_BASE_URL}/?workspace-invite=1&token={raw_token}"
    try:
        send_mail(
            f"Invitation to join {workspace.name} on SentinelAI",
            (
                f"You have been invited to join the {workspace.name} workspace as {role}.\n\n"
                "Sign in to the SentinelAI account that uses this email address, then accept the invitation here:\n\n"
                f"{invitation_url}\n\n"
                "This invitation expires in seven days and can be used once."
            ),
            settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False,
        )
    except Exception:
        invitation.delete()
        return Response(
            {"detail": "Invitation email could not be delivered. Configure SMTP and try again."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.CREATE,
        entity_type="WorkspaceInvitation", entity_id=str(invitation.pk),
        summary=f"Invited {email} to workspace {workspace.name}",
        metadata={"workspace_id": str(workspace.pk), "role": role},
    )
    return Response({
        "created": True, "email": email, "role": role,
        "expires_at": invitation.expires_at,
        "detail": "Invitation email sent.",
    }, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def accept_workspace_invitation(request):
    raw_token = str(request.data.get("token", "")).strip()
    if not raw_token or len(raw_token) > 256:
        return Response({"detail": "The invitation token is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    invitation = WorkspaceInvitation.objects.select_related("workspace").filter(
        token_hash=token_hash, accepted_at__isnull=True, revoked_at__isnull=True,
        expires_at__gt=timezone.now(),
    ).first()
    if not invitation:
        return Response({"detail": "The invitation token is invalid, expired or already used."}, status=status.HTTP_400_BAD_REQUEST)
    if not request.user.is_active or not request.user.email or request.user.email.casefold() != invitation.email.casefold():
        return Response({"detail": "Sign in with the active account that received this invitation."}, status=status.HTTP_403_FORBIDDEN)
    if not (
        request.user.is_staff or request.user.is_superuser
        or request.user.groups.filter(name__in=RESEARCH_GROUPS).exists()
    ):
        return Response({"detail": "Your account needs an authorised SentinelAI role before joining a workspace."}, status=status.HTTP_403_FORBIDDEN)

    with transaction.atomic():
        membership, created = WorkspaceMembership.objects.get_or_create(
            workspace=invitation.workspace, user=request.user,
            defaults={"role": invitation.role},
        )
        if not created and membership.role not in ("owner", "admin"):
            membership.role = invitation.role
            membership.save(update_fields=["role"])
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=["accepted_at"])
        AuditEvent.objects.create(
            actor=request.user, action=AuditEvent.Action.UPDATE,
            entity_type="WorkspaceInvitation", entity_id=str(invitation.pk),
            summary=f"Accepted workspace invitation for {invitation.workspace.name}",
            metadata={"workspace_id": str(invitation.workspace_id), "role": membership.role},
        )
    return Response({
        "accepted": True, "workspace_id": str(invitation.workspace_id),
        "workspace": invitation.workspace.name, "role": membership.role,
    })


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def revoke_workspace_invitation(request, invitation_id):
    invitation = WorkspaceInvitation.objects.select_related("workspace").filter(pk=invitation_id).first()
    if not invitation:
        return Response({"detail": "Invitation was not found."}, status=status.HTTP_404_NOT_FOUND)
    if not _can_manage(request.user, invitation.workspace):
        return Response({"detail": "Only workspace owners and administrators can revoke invitations."}, status=status.HTTP_403_FORBIDDEN)
    if invitation.accepted_at:
        return Response({"detail": "An accepted invitation cannot be revoked."}, status=status.HTTP_409_CONFLICT)
    if invitation.revoked_at:
        return Response({"revoked": True})
    invitation.revoked_at = timezone.now()
    invitation.save(update_fields=["revoked_at"])
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.UPDATE,
        entity_type="WorkspaceInvitation", entity_id=str(invitation.pk),
        summary=f"Revoked workspace invitation for {invitation.email}",
        metadata={"workspace_id": str(invitation.workspace_id)},
    )
    return Response({"revoked": True})

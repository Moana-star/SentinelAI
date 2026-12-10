from django.utils import timezone
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import Subscription


ANALYST_GROUPS = {"Administrator", "Security Analyst"}
RESEARCH_GROUPS = ANALYST_GROUPS | {"Research Evaluator"}


def _in_groups(user, names):
    return user.is_authenticated and (
        user.is_superuser or user.is_staff or user.groups.filter(name__in=names).exists()
    )


class IsAnalystOrAdmin(BasePermission):
    message = "An Administrator or Security Analyst role is required."

    def has_permission(self, request, view):
        return _in_groups(request.user, ANALYST_GROUPS)


class IsResearchRole(BasePermission):
    message = "An authorised SentinelAI research role is required."

    def has_permission(self, request, view):
        return _in_groups(request.user, RESEARCH_GROUPS)


class IsAdministrator(BasePermission):
    message = "An Administrator role is required."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and (
            user.is_superuser or user.is_staff or user.groups.filter(name="Administrator").exists()
        )


class IsAnalystOrAdminOrReadOnlyResearch(BasePermission):
    """Research roles may inspect workspace records but cannot mutate them."""

    message = "An authorised research role is required for read access; analyst or administrator access is required to change records."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return _in_groups(request.user, RESEARCH_GROUPS)
        return _in_groups(request.user, ANALYST_GROUPS)


class HasResearcherEntitlement(BasePermission):
    """Require an active, unexpired Researcher plan for paid research mutations."""

    message = "An active Researcher subscription is required to queue cross-dataset evaluations. Previous results remain readable."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if not user.is_authenticated:
            return False
        if user.is_superuser or user.is_staff or user.groups.filter(name="Administrator").exists():
            return True
        return Subscription.objects.filter(
            user=user,
            plan_code="researcher_monthly",
            status=Subscription.Status.ACTIVE,
            expires_at__gt=timezone.now(),
        ).exists()

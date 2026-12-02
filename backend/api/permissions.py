from rest_framework.permissions import BasePermission

ANALYST_GROUPS = {"Administrator", "Security Analyst"}
RESEARCH_GROUPS = ANALYST_GROUPS | {"Research Evaluator"}


def has_workspace_access(user):
    """Return whether an authenticated user has an explicit SentinelAI role."""
    return bool(
        user.is_authenticated
        and (
            user.is_superuser
            or user.groups.filter(name__in=RESEARCH_GROUPS).exists()
        )
    )


def _in_groups(user, names):
    return bool(
        user.is_authenticated
        and (user.is_superuser or user.groups.filter(name__in=names).exists())
    )


class IsAnalystOrAdmin(BasePermission):
    message = "An Administrator or Security Analyst role is required."

    def has_permission(self, request, view):
        return _in_groups(request.user, ANALYST_GROUPS)


class IsResearchRole(BasePermission):
    message = "An authorised SentinelAI research role is required."

    def has_permission(self, request, view):
        return _in_groups(request.user, RESEARCH_GROUPS)

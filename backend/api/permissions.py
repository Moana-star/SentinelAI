from rest_framework.permissions import BasePermission, SAFE_METHODS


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

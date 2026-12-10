from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .mpesa import billing_summary, initiate_mpesa_payment, mpesa_callback, payment_status
from .workspace_api import (
    InstitutionWorkspaceViewSet, ResearchProjectViewSet, ThreatIntelligenceViewSet,
)

from .workspace_invitations import (\n    workspace_invitations, accept_workspace_invitation, revoke_workspace_invitation,\n)\n\nfrom .views import (
    AlertViewSet,
    CaseEventViewSet,
    EvidenceAttachmentViewSet,
    SecurityCaseViewSet,
    UserNotificationViewSet,
    CrossDatasetEvaluationViewSet,
    AuditEventViewSet,
    DatasetRecordViewSet,
    DetectionRunViewSet,
    InvestigationViewSet,
    InvestigationEventViewSet,
    csrf_cookie,
    register_account,
    verify_email,
    resend_email_verification,
    request_password_reset,
    confirm_password_reset,
    health_check,
    list_user_sessions,
    revoke_user_session,
    overview,
    session_login,
    session_logout,
    session_status,
)

router = DefaultRouter()
router.register("workspaces", InstitutionWorkspaceViewSet, basename="institution-workspace")
router.register("projects", ResearchProjectViewSet, basename="research-project")
router.register("threat-intelligence", ThreatIntelligenceViewSet, basename="threat-intelligence")
router.register("datasets", DatasetRecordViewSet, basename="dataset")
router.register("runs", DetectionRunViewSet, basename="detection-run")
router.register("cross-dataset-evaluations", CrossDatasetEvaluationViewSet, basename="cross-dataset-evaluation")
router.register("alerts", AlertViewSet, basename="alert")
router.register("investigations", InvestigationViewSet, basename="investigation")
router.register("investigation-events", InvestigationEventViewSet, basename="investigation-event")
router.register("cases", SecurityCaseViewSet, basename="security-case")
router.register("case-events", CaseEventViewSet, basename="case-event")
router.register("case-evidence", EvidenceAttachmentViewSet, basename="case-evidence")
router.register("notifications", UserNotificationViewSet, basename="notification")
router.register("audit-events", AuditEventViewSet, basename="audit-event")

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("overview/", overview, name="overview"),
    path("auth/csrf/", csrf_cookie, name="auth-csrf"),
    path("auth/session/", session_status, name="auth-session"),
    path("auth/login/", session_login, name="auth-login"),
    path("auth/register/", register_account, name="auth-register"),
    path("auth/email/verify/", verify_email, name="auth-email-verify"),
    path("auth/email/resend-verification/", resend_email_verification, name="auth-email-resend-verification"),
    path("auth/password-reset/request/", request_password_reset, name="auth-password-reset-request"),
    path("auth/password-reset/confirm/", confirm_password_reset, name="auth-password-reset-confirm"),
    path("auth/logout/", session_logout, name="auth-logout"),
    path("auth/sessions/", list_user_sessions, name="auth-sessions"),
    path("auth/sessions/<str:session_id>/", revoke_user_session, name="auth-session-revoke"),
    path("billing/", billing_summary, name="billing-summary"),
    path("payments/mpesa/stk-push/", initiate_mpesa_payment, name="mpesa-stk-push"),
    path("payments/mpesa/callback/<str:token>/", mpesa_callback, name="mpesa-callback"),
    path("payments/<uuid:payment_id>/", payment_status, name="payment-status"),\n    path("workspaces/<uuid:workspace_id>/invitations/", workspace_invitations, name="workspace-invitations"),\n    path("workspace-invitations/accept/", accept_workspace_invitation, name="workspace-invitation-accept"),\n    path("workspace-invitations/<uuid:invitation_id>/revoke/", revoke_workspace_invitation, name="workspace-invitation-revoke"),
    path("", include(router.urls)),
]

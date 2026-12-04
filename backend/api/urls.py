from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AlertViewSet,
    AuditEventViewSet,
    DatasetRecordViewSet,
    DetectionRunViewSet,
    InvestigationViewSet,
    csrf_cookie,
    register_account,
    request_password_reset,
    confirm_password_reset,
    health_check,
    overview,
    session_login,
    session_logout,
    session_status,
)

router = DefaultRouter()
router.register("datasets", DatasetRecordViewSet, basename="dataset")
router.register("runs", DetectionRunViewSet, basename="detection-run")
router.register("alerts", AlertViewSet, basename="alert")
router.register("investigations", InvestigationViewSet, basename="investigation")
router.register("audit-events", AuditEventViewSet, basename="audit-event")

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("overview/", overview, name="overview"),
    path("auth/csrf/", csrf_cookie, name="auth-csrf"),
    path("auth/session/", session_status, name="auth-session"),
    path("auth/login/", session_login, name="auth-login"),
    path("auth/register/", register_account, name="auth-register"),
    path("auth/password-reset/request/", request_password_reset, name="auth-password-reset-request"),
    path("auth/password-reset/confirm/", confirm_password_reset, name="auth-password-reset-confirm"),
    path("auth/logout/", session_logout, name="auth-logout"),
    path("", include(router.urls)),
]

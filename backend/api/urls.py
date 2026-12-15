from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .mpesa import billing_summary, initiate_mpesa_payment, mpesa_callback, payment_status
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
    ingest_live_telemetry,
    live_threat_findings,
    manage_network_sensors,
    update_network_sensor,
    update_live_investigation,
)

router = DefaultRouter()
router.register("datasets", DatasetRecordViewSet, basename="dataset")
router.register("runs", DetectionRunViewSet, basename="detection-run")
router.register("alerts", AlertViewSet, basename="alert")
router.register("investigations", InvestigationViewSet, basename="investigation")
router.register("audit-events", AuditEventViewSet, basename="audit-event")

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("sensors/ingest/", ingest_live_telemetry, name="live-telemetry-ingest"),
    path("sensors/", manage_network_sensors, name="network-sensors"),
    path("sensors/<uuid:sensor_id>/", update_network_sensor, name="network-sensor-update"),
    path("live-findings/", live_threat_findings, name="live-threat-findings"),
    path("live-investigations/<uuid:investigation_id>/", update_live_investigation, name="live-threat-investigation-update"),
    path("overview/", overview, name="overview"),
    path("auth/csrf/", csrf_cookie, name="auth-csrf"),
    path("auth/session/", session_status, name="auth-session"),
    path("auth/login/", session_login, name="auth-login"),
    path("auth/register/", register_account, name="auth-register"),
    path("auth/password-reset/request/", request_password_reset, name="auth-password-reset-request"),
    path("auth/password-reset/confirm/", confirm_password_reset, name="auth-password-reset-confirm"),
    path("auth/logout/", session_logout, name="auth-logout"),
    path("billing/", billing_summary, name="billing-summary"),
    path("payments/mpesa/stk-push/", initiate_mpesa_payment, name="mpesa-stk-push"),
    path("payments/mpesa/callback/<str:token>/", mpesa_callback, name="mpesa-callback"),
    path("payments/<uuid:payment_id>/", payment_status, name="payment-status"),
    path("", include(router.urls)),
]

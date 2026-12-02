from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AlertViewSet,
    AuditEventViewSet,
    DatasetRecordViewSet,
    DetectionRunViewSet,
    InvestigationViewSet,
    health_check,
    overview,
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
    path("", include(router.urls)),
]

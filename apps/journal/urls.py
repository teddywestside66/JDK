from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DashboardView, EntryViewSet, GoalViewSet

router = DefaultRouter()
router.register("entries", EntryViewSet, basename="entry")
router.register("goals", GoalViewSet, basename="goal")

app_name = "journal"
urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("", include(router.urls)),
]

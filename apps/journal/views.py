from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Entry, Goal
from .serializers import (
    DashboardSerializer,
    EntryFilterSerializer,
    EntrySerializer,
    GoalFilterSerializer,
    GoalSerializer,
)
from .services import DashboardService, GoalService


class OwnedRecordViewSet(viewsets.ModelViewSet):
    """La autorización se aplica antes de recuperar cualquier registro."""

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filter_serializer_class = None

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset.none()
        queryset = self.queryset.for_user(self.request.user)
        # Los filtros de lista no modifican la búsqueda de una instancia.
        if self.action == "list":
            params = self.filter_serializer_class(data=self.request.query_params)
            params.is_valid(raise_exception=True)
            queryset = queryset.filter(**params.validated_data)
        return queryset

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


@extend_schema(tags=["Bitácora"])
@extend_schema_view(list=extend_schema(parameters=[EntryFilterSerializer]))
class EntryViewSet(OwnedRecordViewSet):
    queryset = Entry.objects.select_related("goal")
    serializer_class = EntrySerializer
    filter_serializer_class = EntryFilterSerializer
    search_fields = ["title", "body"]
    ordering_fields = ["occurred_on", "created_at"]


@extend_schema(tags=["Metas"])
@extend_schema_view(list=extend_schema(parameters=[GoalFilterSerializer]))
class GoalViewSet(OwnedRecordViewSet):
    queryset = Goal.objects.all()
    serializer_class = GoalSerializer
    filter_serializer_class = GoalFilterSerializer
    search_fields = ["title", "description"]
    ordering_fields = ["target_date", "created_at", "progress"]

    def perform_create(self, serializer):
        serializer.instance = GoalService.create(
            owner=self.request.user, fields=serializer.validated_data
        )

    def perform_update(self, serializer):
        serializer.instance = GoalService.update(
            instance=serializer.instance, fields=serializer.validated_data
        )

    @extend_schema(request=None, responses=GoalSerializer)
    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        goal = GoalService.update(
            instance=self.get_object(), fields={"status": Goal.Status.COMPLETED}
        )
        return Response(self.get_serializer(goal).data)


class DashboardView(APIView):
    @extend_schema(responses=DashboardSerializer, tags=["Resumen"])
    def get(self, request):
        data = DashboardService.summarize(user=request.user)
        return Response(DashboardSerializer(data, context={"request": request}).data)

from django.utils import timezone
from rest_framework import serializers

from .models import Entry, Goal


class GoalSerializer(serializers.ModelSerializer):
    progress = serializers.IntegerField(min_value=0, max_value=100, required=False)

    class Meta:
        model = Goal
        fields = [
            "id",
            "title",
            "description",
            "target_date",
            "progress",
            "status",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "completed_at", "created_at", "updated_at"]


class EntrySerializer(serializers.ModelSerializer):
    goal = serializers.PrimaryKeyRelatedField(
        queryset=Goal.objects.none(), allow_null=True, required=False
    )
    goal_title = serializers.CharField(source="goal.title", read_only=True, default=None)

    class Meta:
        model = Entry
        fields = [
            "id",
            "title",
            "body",
            "kind",
            "occurred_on",
            "goal",
            "goal_title",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            self.fields["goal"].queryset = Goal.objects.for_user(request.user)

    def validate_occurred_on(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError(
                "Los registros describen experiencias pasadas o de hoy. "
                "Para el futuro, crea una meta."
            )
        return value


class EntryFilterSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=Entry.Kind.choices, required=False)
    goal = serializers.UUIDField(required=False)


class GoalFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Goal.Status.choices, required=False)


class DashboardSerializer(serializers.Serializer):
    entries_count = serializers.IntegerField()
    achievements_count = serializers.IntegerField()
    active_goals_count = serializers.IntegerField()
    completed_goals_count = serializers.IntegerField()
    recent_entries = EntrySerializer(many=True)
    upcoming_goals = GoalSerializer(many=True)

"""Reglas de progreso y consultas agregadas del resumen."""

from django.db import transaction
from django.db.models import Count, F, Q
from django.utils import timezone

from .models import Entry, Goal


class GoalService:
    @staticmethod
    def normalize_progress(*, fields, instance=None):
        values = dict(fields)
        progress = values.get("progress", instance.progress if instance else 0)
        status = values.get("status", instance.status if instance else Goal.Status.ACTIVE)
        if (
            instance
            and instance.status == Goal.Status.COMPLETED
            and values.get("status") in {Goal.Status.ACTIVE, Goal.Status.PAUSED}
            and "progress" not in values
        ):
            progress = 0
        if values.get("status") == Goal.Status.COMPLETED or progress == 100:
            values.update(
                progress=100,
                status=Goal.Status.COMPLETED,
                completed_at=(instance.completed_at if instance else None) or timezone.now(),
            )
        else:
            values.update(
                progress=min(progress, 99),
                completed_at=None,
                status=Goal.Status.ACTIVE if status == Goal.Status.COMPLETED else status,
            )
        return values

    @classmethod
    def create(cls, *, owner, fields):
        return Goal.objects.create(owner=owner, **cls.normalize_progress(fields=fields))

    @classmethod
    def update(cls, *, instance, fields):
        # Serializa cambios simultáneos para no perder el estado de finalización.
        with transaction.atomic():
            locked = Goal.objects.select_for_update().get(pk=instance.pk, owner=instance.owner)
            for key, value in cls.normalize_progress(fields=fields, instance=locked).items():
                setattr(locked, key, value)
            locked.save()
            return locked


class DashboardService:
    @staticmethod
    def summarize(*, user):
        entries = Entry.objects.for_user(user)
        goals = Goal.objects.for_user(user)
        entry_counts = entries.aggregate(
            entries_count=Count("id"),
            achievements_count=Count("id", filter=Q(kind=Entry.Kind.ACHIEVEMENT)),
        )
        goal_counts = goals.aggregate(
            active_goals_count=Count("id", filter=Q(status=Goal.Status.ACTIVE)),
            completed_goals_count=Count("id", filter=Q(status=Goal.Status.COMPLETED)),
        )
        return {
            **entry_counts,
            **goal_counts,
            "recent_entries": entries.select_related("goal")[:5],
            "upcoming_goals": goals.filter(status=Goal.Status.ACTIVE).order_by(
                F("target_date").asc(nulls_last=True),
                "-created_at",
            )[:3],
        }

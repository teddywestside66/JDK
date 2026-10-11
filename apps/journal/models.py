import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class OwnedQuerySet(models.QuerySet):
    def for_user(self, user):
        return self.filter(owner=user)


class OwnedRecord(models.Model):
    """Campos compartidos y consultas restringidas al propietario."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    objects = OwnedQuerySet.as_manager()

    class Meta:
        abstract = True


class Goal(OwnedRecord):
    class Status(models.TextChoices):
        ACTIVE = "active", "En marcha"
        PAUSED = "paused", "En pausa"
        COMPLETED = "completed", "Completada"

    title = models.CharField(max_length=180)
    description = models.TextField(blank=True, max_length=5000)
    target_date = models.DateField(null=True, blank=True)
    progress = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=12, choices=Status, default=Status.ACTIVE)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "status", "target_date"])]
        constraints = [
            models.CheckConstraint(condition=Q(progress__lte=100), name="goal_progress_lte_100"),
            models.CheckConstraint(
                condition=(
                    Q(status="completed", progress=100, completed_at__isnull=False)
                    | (~Q(status="completed") & Q(progress__lt=100, completed_at__isnull=True))
                ),
                name="goal_consistent_completion",
            ),
        ]

    def __str__(self):
        return self.title


class Entry(OwnedRecord):
    class Kind(models.TextChoices):
        ACHIEVEMENT = "achievement", "Logro"
        LEARNING = "learning", "Aprendizaje"
        REFLECTION = "reflection", "Reflexión"

    title = models.CharField(max_length=180)
    body = models.TextField(max_length=10000)
    kind = models.CharField(max_length=12, choices=Kind, default=Kind.ACHIEVEMENT)
    occurred_on = models.DateField()
    goal = models.ForeignKey(
        Goal, on_delete=models.SET_NULL, null=True, blank=True, related_name="entries"
    )

    class Meta:
        ordering = ["-occurred_on", "-created_at"]
        indexes = [
            models.Index(fields=["owner", "-occurred_on"]),
            models.Index(fields=["owner", "kind"]),
        ]

    def __str__(self):
        return self.title

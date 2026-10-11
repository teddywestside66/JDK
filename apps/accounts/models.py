from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

from .managers import UserManager


class User(AbstractUser):
    """Identidad de la aplicación, autenticada mediante email."""

    username = None
    email = models.EmailField("correo electrónico", unique=True)
    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique")
        ]
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email

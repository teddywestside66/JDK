"""Casos de uso de cuentas. No dependen del protocolo HTTP."""

from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from rest_framework.exceptions import AuthenticationFailed, ValidationError

from .models import User


class AccountService:
    @staticmethod
    def register(*, email, password, first_name, last_name=""):
        try:
            with transaction.atomic():
                return User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
        except IntegrityError as error:
            raise ValidationError({"email": ["Ya existe una cuenta con este correo."]}) from error

    @staticmethod
    def authenticate(*, email, password):
        user = authenticate(username=User.objects.normalize_email(email), password=password)
        if user is None:
            raise AuthenticationFailed("El correo o la contraseña no son correctos.")
        return user

    @staticmethod
    def update_profile(*, user, **fields):
        # Lista explícita para impedir asignación masiva de permisos.
        changes = {
            key: value for key, value in fields.items() if key in {"first_name", "last_name"}
        }
        for key, value in changes.items():
            setattr(user, key, value)
        if changes:
            user.save(update_fields=list(changes))
        return user

    @staticmethod
    def change_password(*, user, new_password):
        user.set_password(new_password)
        user.save(update_fields=["password"])

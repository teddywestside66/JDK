from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection


class Command(BaseCommand):
    help = "Comprueba la conexión sin mostrar credenciales ni modificar tablas."

    def handle(self, *args, **options):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
                if connection.vendor == "postgresql":
                    cursor.execute("SELECT current_schema()")
                    if cursor.fetchone()[0] != "app":
                        raise CommandError(
                            "Conexión correcta, pero falta el esquema app. "
                            "Ejecuta supabase/bootstrap.sql."
                        )
        except DatabaseError as error:
            raise CommandError(
                "No se pudo conectar. Revisa DATABASE_URL, la contraseña, "
                "el puerto 5432 y el acceso de red."
            ) from error
        self.stdout.write(self.style.SUCCESS(f"Conexión correcta: {connection.vendor}."))

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction


class Command(BaseCommand):
    help = "Prepara el esquema privado app de Supabase antes de las migraciones."

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            raise CommandError("Este comando necesita DATABASE_URL de PostgreSQL/Supabase.")
        sql = (settings.BASE_DIR / "supabase" / "bootstrap.sql").read_text()
        try:
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(sql)
        except DatabaseError as error:
            raise CommandError(
                "No se pudo preparar el esquema. Comprueba la conexión y los permisos del rol."
            ) from error
        self.stdout.write(self.style.SUCCESS("Esquema privado app preparado."))

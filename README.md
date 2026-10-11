# Rumbo

Bitácora personal para guardar logros, aprendizajes y reflexiones, y llevar el
avance de metas futuras. Python **3.14**, Django **5.2 LTS**, Django REST Framework
y PostgreSQL de **Supabase**. Frontend en plantillas Django, CSS y JavaScript
orientado a objetos, sin una compilación adicional de Node.

## Ejecutar en este equipo

Python 3.14 y las dependencias ya están instalados en `.venv`. Completa tu
conexión de Supabase siguiendo [supabase/CONEXION.md](supabase/CONEXION.md), o
deja `DATABASE_URL` vacío para desarrollo con SQLite. Después ejecuta:

```bash
.venv/bin/python manage.py check_database
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Abre **http://127.0.0.1:8000/** y crea tu cuenta. La aplicación comienza vacía;
no incluye registros ni credenciales ficticias. Django administra las cuentas,
las sesiones y los permisos; Supabase almacena los datos en su PostgreSQL.

Para instalar desde cero con [uv](https://docs.astral.sh/uv/):

```bash
uv python install 3.14
uv sync --frozen
cp .env.example .env
```

Genera una clave local con `uv run python -c 'import secrets; print(secrets.token_urlsafe(64))'`
y guárdala como `DJANGO_SECRET_KEY` en `.env`. No subas `.env` al repositorio.
También puedes usar Python 3.14 con `pip install -r requirements.txt`.

## Qué puedes hacer

- Crear, editar, buscar, filtrar y eliminar registros con fecha y tipo de momento.
- Crear metas con motivación, fecha opcional, estado y porcentaje de avance.
- Vincular un registro a una meta propia. Eliminar una meta conserva sus registros.
- Completar una meta al llegar al 100%, pausarla o reabrirla para seguir trabajando.
- Ver un resumen personal con indicadores, registros recientes y próximas metas.
- Actualizar tu nombre y contraseña, e iniciar y cerrar sesión.
- Usar la interfaz en escritorio y móvil, con navegación por teclado y diálogos accesibles.

Los registros admiten fechas pasadas y de hoy. Las metas representan intenciones
futuras. El avance se actualiza manualmente; crear un registro vinculado no
cambia automáticamente el porcentaje de la meta.

## API REST

Prefijo: `/api/v1/`. Documentación interactiva: **`/api/docs/`**; esquema OpenAPI:
**`/api/schema/`**. Entra a tu cuenta antes de consultar la documentación.

| Método | Ruta | Acción |
| --- | --- | --- |
| GET | `auth/csrf/` | Obtener token CSRF y cookie |
| POST | `auth/register/` | Crear cuenta e iniciar sesión |
| POST | `auth/login/` | Iniciar sesión |
| POST | `auth/logout/` | Cerrar sesión |
| GET / PATCH | `me/` | Consultar / editar perfil |
| POST | `me/password/` | Cambiar contraseña |
| GET | `dashboard/` | Consultar resumen personal |
| GET / POST | `entries/` | Listar / crear registros |
| GET / PATCH / DELETE | `entries/{uuid}/` | Consultar / editar / eliminar registro |
| GET / POST | `goals/` | Listar / crear metas |
| GET / PATCH / DELETE | `goals/{uuid}/` | Consultar / editar / eliminar meta |
| POST | `goals/{uuid}/complete/` | Completar meta |

Las listas están paginadas a 25 resultados y aceptan `page`, `search` y
`ordering`. Registros: filtros `kind` (`achievement`, `learning`, `reflection`)
y `goal` (UUID). Metas: filtro `status` (`active`, `paused`, `completed`).
Los errores de validación devuelven `400`; un recurso ajeno devuelve `404`.
La autenticación usa cookies de sesión. Las solicitudes de escritura requieren
`X-CSRFToken`, incluyendo el registro y el inicio de sesión. El token se renueva
al entrar o cambiar la contraseña: vuelve a leer la cookie después de esas acciones.

Ejemplo de registro, con sesión y cabecera CSRF:

```json
{
  "title": "Terminé mi primer proyecto",
  "body": "Apliqué lo que aprendí sobre clases y responsabilidades.",
  "kind": "achievement",
  "occurred_on": "2026-10-06",
  "goal": null
}
```

## Arquitectura

```text
config/                 Configuración, rutas y entrada WSGI/ASGI
apps/accounts/          Identidad, perfiles y sesiones
apps/journal/           Metas, registros y resumen
  models.py             Persistencia, restricciones e índices
  serializers.py        Validación y representación de la API
  services.py           Reglas de negocio y consultas agregadas
  views.py              Adaptación HTTP y autorización por propietario
apps/web/               Vistas de las páginas
templates/              Estructura accesible de la interfaz
static/                 Estilos, iconos y clases del frontend
supabase/               Preparación del esquema y guía de conexión
scripts/browser_checks.py  Verificación del flujo real en navegador
```

Se usa la herencia para los campos comunes y la autorización de los recursos,
y servicios para los casos de uso que tienen reglas propias. El ORM resuelve
la persistencia sin añadir una capa de repositorios que replique sus métodos.
Las vistas no incorporan reglas de negocio. El resumen usa cuatro consultas
independientes del número de registros; las listas usan índices, paginación y
`select_related` para evitar una consulta extra por cada meta vinculada.

Cada consulta de registros y metas se restringe al propietario de la sesión.
El propietario nunca procede del cuerpo de una solicitud. En Supabase, las
tablas viven en el esquema privado `app`, fuera de Data API; el navegador se
comunica únicamente con Django.

## Verificación

```bash
.venv/bin/python manage.py test --settings=config.test_settings
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py spectacular --file /tmp/rumbo-schema.yml --validate --fail-on-warn
node --check static/app.js
```

Las pruebas usan una base temporal SQLite y nunca modifican Supabase.
Para la prueba opcional de escritorio y móvil:

```bash
uv sync --frozen --group browser
uv run playwright install chromium --only-shell
.venv/bin/python manage.py test scripts.browser_checks --settings=config.test_settings
```

Puedes indicar un navegador con `CHROME_PATH`. Las capturas se guardan en
`/tmp/rumbo-preview/`. El conjunto comprueba registro, metas, registros,
búsqueda, edición, eliminación, perfil, contraseña, cierre de sesión y navegación móvil.

## Producción

El `Dockerfile` utiliza Python 3.14 y Gunicorn. Configura un secreto aleatorio
de al menos 50 caracteres, `DJANGO_DEBUG=False`, `DATABASE_URL`, el dominio
en `DJANGO_ALLOWED_HOSTS` y su origen HTTPS en `DJANGO_CSRF_TRUSTED_ORIGINS`.
Ejecuta las migraciones como tarea de despliegue antes de iniciar el servicio.

```bash
docker build -t rumbo .
docker run --rm --env-file .env -p 8000:8000 rumbo
```

Sirve la aplicación detrás de HTTPS. Activa `DJANGO_TRUST_PROXY` solamente si
tu proxy elimina y reescribe `X-Forwarded-Proto`. Los archivos estáticos los
sirve WhiteNoise. `/health/` verifica que el proceso responde; la conectividad
de la base de datos se comprueba con `check_database`.

La limitación de solicitudes usa la caché local de Django. Para varias réplicas,
configura una caché compartida y límites en el proxy. El restablecimiento de
contraseña por correo y la exportación de datos no están implementados.
La tipografía de Google Fonts es opcional: hay fuentes del sistema como alternativa.

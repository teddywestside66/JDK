-- Ejecutar una vez en Supabase SQL Editor antes de `python manage.py migrate`.
-- Mantener `app` fuera de Settings > Data API > Exposed schemas.
-- Django controla el acceso mediante sesiones y permisos; no usa Supabase Auth.
CREATE SCHEMA IF NOT EXISTS app;
REVOKE ALL ON SCHEMA app FROM PUBLIC, anon, authenticated;
-- La conexión de Django debe usar un rol servidor con permisos sobre este esquema.

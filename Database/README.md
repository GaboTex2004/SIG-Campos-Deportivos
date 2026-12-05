# Esquema de base de datos propio (Grupo 18)

Ver el diagnóstico completo de lectura ejecutado contra Supabase en `DIAGNOSTICO_SCHEMA_PENDIENTE.md` y la guía paso a paso de instalación en `PROCEDIMIENTO_INSTALACION_SUPABASE.md`.

## Resumen real (actualizado 2026-12-04)

- Conexión TLS verificada (`PostgreSQL 17.12`, sesión `default_transaction_read_only=on`).
- **PostGIS ya está habilitado** en Supabase (`GET /api/health/db` devuelve `status: "ok"`, `postgis: true`, `schema: "pending"`).
- El esquema `public` aún tiene **0 tablas** en Supabase. **Decisión 2026-12-03:** no se depende del SQL del Grupo 2; el Grupo 18 versiona e instala su **esquema propio** desde `migrations/`.
- No se ejecutó DDL ni migración remota sin autorización expresa.
- **Migraciones versionadas:**
  - `migrations/001_sig_deportivo_schema.sql` — esquema propio con **modelo mixto** (`sede`/`area`/`edificio` como `MultiPolygon`, `punto_interes` como `Point`, `via` como `LineString`, todo en `EPSG:4326`), restricciones de evidencia, índices GiST y vistas (`v_leyenda`, `v_mapa`, `v_control_calidad`). Validado en PostGIS 16 local (idempotente).
  - `migrations/002_seed_catalogos.sql` — catálogos (`tipo_area`, `tipo_punto`, `tipo_via`, `deporte`) y sedes iniciales (`CAMPUS`, `CU`, `VALLECITO`).
  - `migrations/003_supabase_security_rls.sql` — Row Level Security (RLS) en las 14 tablas, vistas `SECURITY INVOKER`, bloqueo de escrituras públicas (`PUBLIC`/`anon`/`authenticated`), endurecimiento de `search_path` y plantilla de roles separados (`sig_g18_readonly` / `sig_g18_importer`).
- En modo definitivo (`DATA_SOURCE=postgis`, por defecto), todos los endpoints de datos devuelven `503 SCHEMA_PENDING` mientras falte el esquema propio. En desarrollo local, el equipo puede trabajar sin credenciales usando `DATA_SOURCE=geojson` (bloqueado automáticamente en `APP_ENV=production`).
- Mantener separación de privilegios: rol de solo lectura para Backend y credenciales de escritura controlada únicamente para el ETL GIS autorizado.

# Esquema de base de datos propio (en diseño)

Ver el diagnóstico completo de lectura ejecutado contra Supabase en `DIAGNOSTICO_SCHEMA_PENDIENTE.md`.

## Resumen real (cierre Día 1 — 2026-12-02)

- Conexión TLS verificada (`PostgreSQL 17.12`, sesión `default_transaction_read_only=on`).
- **PostGIS ya está habilitado** en Supabase (`GET /api/health/db` devuelve `status: "ok"`, `postgis: true`, `schema: "pending"`).
- El esquema `public` aún tiene **0 tablas**. **Decisión 2026-12-03:** no se espera el SQL del Grupo 2; el Grupo 18 diseñará, versionará e instalará su **esquema propio** en `migrations/`.
- No se ejecutó DDL ni migración remota sin autorización expresa.
- **Borrador versionado:** `migrations/001_sig_deportivo_schema.sql` define todas las capas como `MultiPolygon` (EPSG:4326); `migrations/002_seed_catalogos.sql` carga catálogos y sedes iniciales. **Aún no se ejecutó en Supabase** (decisión 2026-12-03: dejar el SQL listo).
- En modo definitivo (`DATA_SOURCE=postgis`, por defecto), todos los endpoints de datos devuelven `503 SCHEMA_PENDING` mientras falte el esquema propio. En desarrollo local, el equipo puede trabajar sin credenciales usando `DATA_SOURCE=geojson` (bloqueado automáticamente en `APP_ENV=production`).
- Mantener separación de privilegios: rol de solo lectura para Backend y credenciales de escritura controlada únicamente para el ETL GIS autorizado.

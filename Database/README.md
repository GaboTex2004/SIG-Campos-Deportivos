# Contrato de base de datos pendiente

Ver el diagnóstico completo de lectura ejecutado contra Supabase en `DIAGNOSTICO_SCHEMA_PENDIENTE.md`.

## Resumen real (cierre Día 1 — 2026-12-02)

- Conexión TLS verificada (`PostgreSQL 17.12`, sesión `default_transaction_read_only=on`).
- **PostGIS ya está habilitado** en Supabase (`GET /api/health/db` devuelve `status: "ok"`, `postgis: true`, `schema: "pending"`).
- El esquema `public` aún tiene **0 tablas**: falta recibir, revisar y versionar en `migrations/` el SQL oficial completo del Grupo 2 (Rectorado 2).
- No se ejecutó DDL ni migración remota sin autorización expresa.
- En modo definitivo (`DATA_SOURCE=postgis`, por defecto), todos los endpoints de datos devuelven `503 SCHEMA_PENDING` mientras falte alguna tabla común. En desarrollo local, el equipo puede trabajar sin credenciales usando `DATA_SOURCE=geojson` (bloqueado automáticamente en `APP_ENV=production`).
- Mantener separación de privilegios: rol de solo lectura para Backend y credenciales de escritura controlada únicamente para el ETL GIS autorizado.

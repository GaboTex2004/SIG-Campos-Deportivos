# Contrato de base de datos pendiente

Ver el diagnóstico completo de lectura ejecutado contra Supabase en `DIAGNOSTICO_SCHEMA_PENDIENTE.md`.

## Resumen real (2026-12-02)

- Conexión TLS verificada (`PostgreSQL 17.12`, sesión `default_transaction_read_only=on`).
- PostGIS `3.3.7` y pgRouting `3.4.1` están disponibles en el servidor, pero **no habilitados** aún.
- El esquema `public` tiene **0 tablas**: falta recibir, revisar y versionar en `migrations/` el SQL oficial completo del Grupo 2 (Rectorado 2).
- No se ejecutó DDL ni migración remota sin autorización expresa.
- Los endpoints de datos de la API verifican el esquema en tiempo de consulta y devuelven `503 SCHEMA_PENDING` mientras falte PostGIS o alguna tabla común.
- Mantener separación de privilegios: rol de solo lectura para Backend y credenciales de escritura controlada únicamente para el ETL GIS autorizado.

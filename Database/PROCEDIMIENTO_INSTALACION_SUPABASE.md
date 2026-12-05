# Procedimiento autorizado de instalación y verificación en Supabase

> **Regla estricta:** No ejecutar estos pasos sin autorización expresa del responsable del proyecto. No guardar contraseñas ni `DATABASE_URL` en el repositorio ni en `MEMORIA.md`.

## 1. Estado previo verificado (solo lectura)

- Conexión TLS operativa (`PostgreSQL 17.12`, `default_transaction_read_only=on`).
- Extensión **PostGIS** ya habilitada (`GET /api/health/db` → `postgis: true`).
- Esquema `public` con **0 tablas** (`schema: "pending"`).

## 2. Instalación del esquema propio + catálogos + seguridad RLS

Ejecutar en el **SQL Editor** de Supabase (o vía `psql` con el rol propietario) en este orden exacto:

1. `Database/migrations/001_sig_deportivo_schema.sql` — tablas, geometrías mixtas (`MultiPolygon`, `Point`, `LineString` en `EPSG:4326`), restricciones, índices GiST, triggers y vistas (`v_leyenda`, `v_mapa`, `v_control_calidad`).
2. `Database/migrations/002_seed_catalogos.sql` — catálogos (`tipo_area`, `tipo_punto`, `tipo_via`, `deporte`) y sedes iniciales (`CAMPUS`, `CU`, `VALLECITO`).
3. `Database/migrations/003_supabase_security_rls.sql` — activa RLS en las 14 tablas, fija `security_invoker = true` en vistas, bloquea escrituras desde `PUBLIC`/`anon`/`authenticated` y restringe la Data API únicamente a filas verificadas con evidencia.

### Verificación SQL inmediata (solo lectura)

```sql
-- 1. Confirmar versiones aplicadas (debe retornar 1, 2, 3)
SELECT version, descripcion, aplicado_en FROM public.schema_version ORDER BY version;

-- 2. Confirmar tipos geométricos mixtos (EPSG:4326)
SELECT f_table_name, f_geometry_column, srid, type
FROM geometry_columns
WHERE f_table_schema = 'public'
ORDER BY f_table_name;

-- 3. Confirmar RLS habilitado en todas las tablas
SELECT tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;

-- 4. Confirmar catálogos y sedes cargadas
SELECT 'tipo_area' AS tabla, count(*) FROM public.tipo_area
UNION ALL SELECT 'tipo_punto', count(*) FROM public.tipo_punto
UNION ALL SELECT 'tipo_via', count(*) FROM public.tipo_via
UNION ALL SELECT 'deporte', count(*) FROM public.deporte
UNION ALL SELECT 'sede', count(*) FROM public.sede;
```

## 3. Separación de credenciales

1. **Backend web (`DATABASE_URL` en `.env`):** usar rol de **solo lectura** (`sig_g18_readonly` o conexión con `default_transaction_read_only=on` forzado también por `Backend/app/core/database.py`). Nunca usar `service_role` ni credenciales de escritura en el backend público ni en el frontend.
2. **Importador GIS (`GIS/scripts/import_data.py --execute`):** usar rol de escritura controlada (`sig_g18_importer` o credencial temporal autorizada) únicamente al ejecutar cargas aprobadas.

## 4. Verificación desde la aplicación (modo `DATA_SOURCE=postgis`)

```powershell
$env:DATA_SOURCE="postgis"
docker compose up -d --build
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8000/api/health/db
# Esperado: {"status":"ok","schema":"ready","postgis":true,"missing_tables":[]}
Invoke-RestMethod http://127.0.0.1:8000/api/sedes
Invoke-RestMethod http://127.0.0.1:8000/api/catalogos
Invoke-RestMethod http://127.0.0.1:8000/api/leyenda
Invoke-RestMethod http://127.0.0.1:8000/api/mapa/geojson
```

## 5. Importación controlada cuando existan instalaciones confirmadas con evidencia

Actualmente hay **0 instalaciones confirmadas** (`15` digitalizadas pendientes + `15` candidatos OSM adicionales pendientes). Antes de ejecutar `--execute`, registrar evidencia verificable (`evidence`, `verified_at`, `reviewer`) en `GIS/data/review/review_manifest.json` mediante `scripts/review.py set` o `scripts/review.py import-csv` y correr:

```powershell
# 1. Regenerar salidas confirmadas y validar dry-run (SIN abrir conexión a BD)
docker compose run --rm gis python scripts/classify.py
docker compose run --rm gis python scripts/transform.py
docker compose run --rm gis python scripts/import_data.py
# Verificar: eligible=true, error_count=0, rows>0

# 2. SOLO con autorización expresa y DATABASE_URL de escritura autorizada:
docker compose run --rm -e SIG_ALLOW_DB_WRITE=1 -e DATABASE_URL="<URL_ESCRITURA_AUTORIZADA>" gis python scripts/import_data.py --execute

# 3. Verificar carga e idempotencia (segunda ejecución no crea duplicados)
```

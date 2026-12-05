# Procedimiento autorizado de instalación y verificación en Supabase

> **Regla estricta:** No ejecutar estos pasos sin autorización expresa del responsable del proyecto. No guardar contraseñas ni `DATABASE_URL` en el repositorio, logs ni `MEMORIA.md`.

## 1. Diagnóstico previo verificado en Supabase (solo lectura, 2026-12-05)

- Conexión TLS operativa (`PostgreSQL 17.12`, `default_transaction_read_only=on`).
- Extensión **PostGIS** habilitada (`GET /api/health/db` → `postgis: true`).
- Esquema `public` con **0 tablas** (`schema: "pending"`, 10 tablas requeridas ausentes).
- **Validación previa en PostGIS local aislado:** los 3 scripts (`001`, `002`, `003`) fueron probados de extremo a extremo sobre una instancia temporal PostGIS 17 local comprobando tablas, FKs, GiST, triggers, vistas `SECURITY INVOKER`, idempotencia, RLS sin `BYPASSRLS`, aislamiento de `grupo_id = 18` y bloqueo de escrituras/pendientes/cargas para `sig_g18_readonly` y `anon`.

---

## 2. Dónde ejecutar cada script en Supabase y en qué orden

Abrir el **Dashboard de Supabase → SQL Editor → New query** (conectado con el rol administrador `postgres`) y ejecutar exactamente en este orden:

1. **`Database/migrations/001_sig_deportivo_schema.sql`**
   - Crea las 14 tablas del esquema propio (modelo mixto `MultiPolygon` / `Point` / `LineString` en `EPSG:4326`), restricciones `CHECK` de evidencia/geometría, índices GiST, trigger `set_actualizado_en` y vistas (`v_leyenda`, `v_mapa`, `v_control_calidad`).
   - *Resultado esperado:* `Success. No rows returned` (`schema_version` registra versión `1`).
2. **`Database/migrations/002_seed_catalogos.sql`**
   - Inserta catálogos (`tipo_area`, `tipo_punto`, `tipo_via`, `deporte`) y sedes iniciales (`CAMPUS`, `CU`, `VALLECITO`).
   - *Resultado esperado:* `Success. No rows returned` (`schema_version` registra versión `2`).
3. **`Database/migrations/003_supabase_security_rls.sql`**
   - Activa RLS en las **14 tablas**, fija `security_invoker = true` en las 3 vistas, endurece `search_path` y `ALTER DEFAULT PRIVILEGES`, crea los roles `sig_g18_readonly` y `sig_g18_importer` (`NOLOGIN`, **`NOBYPASSRLS`**), aplica políticas de solo lectura (solo filas `verificado = true` con evidencia/fecha) y políticas de escritura acotadas a `grupo_id = 18` para `sig_g18_importer`, bloqueando `carga`, `schema_version` y `v_control_calidad` en Data API y roles públicos.
   - *Resultado esperado:* `Success. No rows returned` (`schema_version` registra versión `3`).
4. **Activación segura de credenciales (solo en Supabase SQL Editor, nunca en archivos versionados):**
   ```sql
   -- Generar contraseñas largas y aleatorias fuera del repositorio
   ALTER ROLE sig_g18_readonly LOGIN PASSWORD '<SECRETO_SOLO_LECTURA>';
   ALTER ROLE sig_g18_importer LOGIN PASSWORD '<SECRETO_IMPORTADOR_G18>';
   ```
   > **Verificación de Data API (PostgREST):** en Supabase → *Project Settings → API*, confirmar que `anon`/`authenticated` únicamente pueden leer catálogos y filas verificadas (`RLS enabled` en las 14 tablas) y que `carga` y `schema_version` devuelven `permission denied` / 0 filas.

---

## 3. Consultas SQL de verificación inmediata (solo lectura)

Ejecutar en el **SQL Editor** de Supabase después de los 4 pasos:

```sql
-- 1. Confirmar migraciones aplicadas (esperado: versiones 1, 2, 3)
SELECT version, descripcion, aplicado_en
FROM public.schema_version
ORDER BY version;

-- 2. Confirmar tipos geométricos mixtos y SRID 4326
SELECT f_table_name, f_geometry_column, srid, type
FROM geometry_columns
WHERE f_table_schema = 'public'
ORDER BY f_table_name;
-- Esperado: area/edificio/sede = MULTIPOLYGON (4326), punto_interes = POINT (4326), via = LINESTRING (4326)

-- 3. Confirmar RLS habilitado en las 14 tablas propias (excluyendo spatial_ref_sys de PostGIS)
SELECT tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public' AND tablename <> 'spatial_ref_sys'
ORDER BY tablename;
-- Esperado: 14 filas con rowsecurity = true

-- 4. Confirmar roles sin BYPASSRLS ni privilegios administrativos
SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolbypassrls, rolcanlogin
FROM pg_roles
WHERE rolname IN ('sig_g18_readonly', 'sig_g18_importer');
-- Esperado: rolsuper=false, rolcreaterole=false, rolcreatedb=false, rolbypassrls=false

-- 5. Confirmar catálogos y sedes cargadas
SELECT 'tipo_area' AS tabla, count(*) FROM public.tipo_area
UNION ALL SELECT 'tipo_punto', count(*) FROM public.tipo_punto
UNION ALL SELECT 'tipo_via', count(*) FROM public.tipo_via
UNION ALL SELECT 'deporte', count(*) FROM public.deporte
UNION ALL SELECT 'sede', count(*) FROM public.sede;
```

---

## 4. Configuración de credenciales y verificación desde Backend (`DATA_SOURCE=postgis`)

1. En `Proyecto/.env` (archivo local no versionado), configurar `DATABASE_URL` usando el rol **`sig_g18_readonly`** (nunca `postgres` ni `service_role`).
2. Levantar y comprobar:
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

---

## 5. Importación controlada (únicamente tras confirmar instalaciones con evidencia)

1. Completar la revisión en `GIS/data/review/plantilla_revision_equipo.csv`, validar con `review.py import-csv --dry-run` e importar a `review_manifest.json`.
2. Ejecutar dry-run (sin abrir conexión a BD):
   ```powershell
   docker compose run --rm gis python scripts/classify.py
   docker compose run --rm gis python scripts/transform.py
   docker compose run --rm gis python scripts/import_data.py
   # Esperado: eligible=true, error_count=0, rows>0
   ```
3. **Solo con autorización expresa**, usando la URL temporal de **`sig_g18_importer`**:
   ```powershell
   docker compose run --rm -e SIG_ALLOW_DB_WRITE=1 -e DATABASE_URL="<URL_SIG_G18_IMPORTER>" gis python scripts/import_data.py --execute
   ```
4. Re-ejecutar `import_data.py --execute` para confirmar idempotencia (0 duplicados) y verificar en `http://127.0.0.1:5173` en modo `DATA_SOURCE=postgis`.

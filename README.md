# SIG Deportivo UAGRM

Grupo 18 · INF442-SA. Aplicación académica pública de lectura; no es una publicación institucional oficial.

## Estado real (corrección verificada — 2026-12-04)

- **Docker y ejecución local:** Operativos con un único comando (`docker compose up -d --build`). Puertos vinculados por defecto a `127.0.0.1` (`BIND_HOST=127.0.0.1`) para evitar exposición innecesaria en redes externas. Ver guía rápida para compañeros en `Docs/GUIA_COMPANEROS.md` o ejecutar `.\iniciar-local.ps1`.
- **Pipeline GIS (perfil `tools`):** Construido y ejecutado con Shapely 2.0.6, GeoPandas 1.0.1 y PyProj 3.7.0.
  - Fuente original intacta (`campos_deportivos_osm_raw.geojson`, SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`): 515 elementos válidos OGC.
  - Extracción complementaria de **UAGRM El Vallecito** (`GIS/data/raw/vallecito/campos_deportivos_vallecito_raw.geojson`, SHA-256 `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a`): 19 elementos OSM sin duplicados respecto a la fuente original (total deduplicado: **534 elementos**).
  - **Selección espacial real:** sobre 3 límites candidatos OSM (`way/165843591` Campus, `way/326801503` Ciudadela, `way/352339564` El Vallecito) → **26 candidatos espaciales** (`13 contenido`, `0 intersectado`, `13 cercano` <= 150 m, `508 exterior`; 21 de Campus/CU + 5 de El Vallecito), con `area_m2_preliminar` calculada en `EPSG:32720` solo sobre polígonos (`null` para puntos). Ver auditoría geométrica de duplicados en `Docs/AUDITORIA_DUPLICADOS_GIS.md`.
- **Modo de trabajo local (`DATA_SOURCE=geojson`) vs. definitivo (`DATA_SOURCE=postgis`):** `postgis` es el modo predeterminado; `geojson` es explícito para desarrollo local (bloqueado automáticamente en `APP_ENV=production`) y funciona sin credenciales de Supabase. Búsqueda bilingüe ES/EN con equivalencias deportivas, filtros facetados, centrado unificado por sede y fichas con OSM ID, superficie preliminar y enlace a OpenStreetMap.
- **Supabase Cloud:** Conexión TLS de solo lectura verificada (`PostgreSQL 17.12`) y **PostGIS ya está habilitado** (`GET /api/health/db` devuelve `status: "ok"`, `postgis: true`, `schema: "pending"`). El **esquema propio del Grupo 18** está versionado en `Database/migrations/` (`001` esquema y `002` catálogos) con **modelo mixto**: `area`/`edificio`/`sede` como `MultiPolygon`, `punto_interes` como `Point` y `via` como `LineString` (EPSG:4326). El SQL se aplicó e idempotencia se verificó en un PostGIS 16 local; **aún no se instaló** en Supabase (`public` tiene 0 tablas y `SCHEMA_PENDING` sigue activo). Decisión 2026-12-03: no se depende del SQL del Grupo 2.
- **Datos universitarios:** **0 confirmados** con evidencia, **15 instalaciones de Campus/CU digitalizadas y pendientes** (13 `area` + 2 `edificio`, todas `MultiPolygon` por ser poligonales), **0 descartados**. El Grupo 18 declara el conjunto completo y de la UAGRM, pero falta evidencia documental/fotográfica. El Vallecito queda diferido; ver `GIS/data/review/digitized/campus_modulos_15_informe.md` y la reconciliación OSM en `osm_reconciliation_report.md`.

Ver además: `Docs/RESUMEN_PROYECTO.md`, `Docs/GUIA_COMPANEROS.md`, `Docs/ESPECIFICACIONES.md`, `Docs/GUIA_OBTENCION_DATOS.md`, `Docs/PENDIENTES_ENTREGA.md`, `Docs/AUDITORIA_DUPLICADOS_GIS.md`, `Docs/ESTADO_IMPLEMENTACION.md`, `AGENTS.md` y `MEMORIA.md`.

## Arquitectura y estructura

- `Frontend/`: React 18, TypeScript, Vite 5, Tailwind CSS 3, Leaflet 1.9 / React Leaflet 4 y Lucide, organizado por features (`map`, `sports`, `search`). 4 capas independientes (campos deportivos, edificios deportivos, accesos/puntos de interés y senderos/vías), leyenda dinámica, filtros, tabla y ficha sincronizados.
- `Backend/`: Monolito modular FastAPI (`core`, `modules/{infrastructure,cartography,catalogs}`). Solo lectura; consultas parametrizadas PostGIS listas pero bloqueadas con `503 SCHEMA_PENDING` hasta instalar y validar el esquema propio.
- `GIS/`: Herramientas CLI independientes (`validate.py`, `review.py`, `classify.py`, `transform.py`, `spatial_select.py`, `reconcile_osm.py`, `import_data.py`, `export_data.py`). Exportación separada por capa en GeoJSON, CSV y Shapefile (`EPSG:4326`).
- `Database/`: Esquema propio versionado (`migrations/001_sig_deportivo_schema.sql`, `migrations/002_seed_catalogos.sql`) y diagnóstico real de Supabase (`DIAGNOSTICO_SCHEMA_PENDIENTE.md`).
- `Docs/`: Arquitectura, análisis OSM, requisitos SIG y estado real.

## Ejecución con Docker

Desde `Proyecto/`:

```powershell
# Verificar configuración Compose sin exponer secretos
docker compose config --quiet

# Levantar frontend y backend (modo definitivo por defecto: DATA_SOURCE=postgis)
docker compose up -d --build
docker compose ps
docker compose logs --tail=100
```

### Modo de trabajo local (`DATA_SOURCE=geojson`)

Para visualizar los límites universitarios candidatos y los candidatos deportivos pendientes en `http://localhost:5173` mientras se implementa el esquema propio (solo permitido con `APP_ENV=development`, bloqueado en `APP_ENV=production`):

```powershell
# Activar modo local (sin modificar .env permanentemente)
$env:DATA_SOURCE="geojson"
docker compose up -d --build

# Desactivar y volver al modo definitivo PostGIS
$env:DATA_SOURCE="postgis"
docker compose up -d --build
```

*(Alternativamente puedes cambiar `DATA_SOURCE=geojson` o `DATA_SOURCE=postgis` en `.env` y ejecutar `docker compose up -d --build`.)*

### URLs verificadas

- `http://localhost:5173` — interfaz web.
- `http://localhost:5173/api/health` — proxy Nginx hacia backend (`200 OK`).
- `http://localhost:8000/api/health` — salud del proceso HTTP (`200 OK`).
- `http://localhost:8000/api/health/db` — salud DB + estado de PostGIS y tablas del esquema propio (`200 OK`, `schema: "pending"`).
- `http://localhost:8000/docs` — documentación Swagger/OpenAPI (`200 OK`).

### Modo desarrollo y detención

```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
docker compose down
```

## Pipeline GIS, revisión humana y pruebas

```powershell
# Construir imagen GIS (perfil tools)
docker compose --profile tools build gis

# 1) Validación topológica y clasificación preservando revisiones humanas
docker compose run --rm gis python scripts/validate.py
docker compose run --rm gis python scripts/review.py init
docker compose run --rm gis python scripts/classify.py
docker compose run --rm gis python scripts/transform.py

# 2) Selección espacial usando límites candidatos (cuando exista GIS/data/raw/boundaries/limites_universitarios_osm_raw.geojson)
docker compose run --rm gis python scripts/spatial_select.py --buffer-m 150

# 3) Preparar capas de trabajo para QGIS/ArcMap y previsualización interna (NO publicada)
docker compose run --rm gis python scripts/review.py prepare-qgis

# 4) Servir previsualización local por HTTP (bajo demanda, sin agregar servicio permanente)
docker compose run --rm -p 127.0.0.1:8085:8085 gis python -m http.server 8085 --bind 0.0.0.0 --directory data/review
# Alternativa local sin Docker: python -m http.server 8085 --bind 127.0.0.1 --directory GIS/data/review
# Abrir: http://127.0.0.1:8085/preview_candidatos_trabajo.html

# 5) Incorporar digitalizaciones reales (ver GIS/data/review/GUIA_DIGITALIZACION_MANUAL.md)
# docker compose run --rm gis python scripts/review.py import-geojson --input data/review/digitized/<capa>.geojson --entity-type area --reviewer g18-rev1

# 6) Reconciliación OSM vs digitalización (auditoría, no confirma pertenencia)
docker compose run --rm gis python scripts/reconcile_osm.py

# 7) Comando único canónico Web + ArcGIS (fuente única en GIS/data/canonical/, Shapefiles/CSV/GeoJSON/ZIP + informe de consistencia)
docker compose run --rm gis python scripts/sync_canonical.py
# Importación controlada de correcciones hechas en ArcMap/ArcGIS Pro (dry-run por defecto; agregar --apply para guardar en review_manifest.json)
# docker compose run --rm gis python scripts/review.py import-arcgis --input <archivo.shp|.zip|.geojson> --reviewer g18-arcmap

# 8) Preflight dry-run de importación y exportaciones académicas definitivas (solo confirmados con evidencia)
docker compose run --rm gis python scripts/import_data.py
docker compose run --rm gis python scripts/export_data.py --layer all --format all --boundaries data/raw/boundaries/limites_universitarios_osm_raw.geojson --with-zip

# 9) Carga transaccional (solo con autorización expresa y DATABASE_URL de escritura)
# SIG_ALLOW_DB_WRITE=1 docker compose run --rm -e SIG_ALLOW_DB_WRITE=1 gis python scripts/import_data.py --execute

# 10) Suite completa de pruebas (43/43)
docker compose run --rm backend python -m pytest -q
docker compose run --rm gis python -m pytest -q
docker build --target build -t sig-deportivo-frontend-test ./Frontend
docker run --rm sig-deportivo-frontend-test npm test
```

## Datos, interoperabilidad ArcGIS, bloqueadores y licencias

- Raw canónico inmutable: `GIS/data/raw/campos_deportivos_osm_raw.geojson` (SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`, datos OpenStreetMap ODbL).
- Interoperabilidad Web ↔ ArcGIS: la aplicación web y los Shapefiles de ArcGIS comparten una única fuente canónica (`GIS/data/canonical/`). Ver `Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md` (paridad 30/30 códigos + 3/3 límites, 0 discrepancias) y `Docs/GUIA_ARCGIS_ARCMAP_PRO.md` (paso a paso para ArcMap 10.8 y ArcGIS Pro).
- Bloqueadores pendientes: instalación autorizada del esquema propio en Supabase, verificación de campo con evidencia para las instalaciones, digitalización de accesos/senderos reales y elaboración del plano final en ArcMap/QGIS (`GIS/cartography/GUIA_PLANO_FINAL.md`). El esquema ya se validó en PostGIS local y el importador `--execute` ya es transaccional e idempotente; falta ejecutarlo contra Supabase con autorización.
- Licencias y atribuciones: ver `THIRD_PARTY_NOTICES.md` y `LICENSES/`.

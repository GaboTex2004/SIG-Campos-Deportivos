# Guía de Entrega Final — SIG Deportivo UAGRM (Grupo 18 · INF442-SA)

> **Estado del inventario a la fecha (`2026-12-05`):** el sistema técnico, la base de datos PostGIS/RLS, la aplicación web, la interoperabilidad Web–ArcGIS y las pruebas automatizadas están completos y verificados. El inventario geográfico real permanece **PRELIMINAR (`0` instalaciones confirmadas con evidencia)** hasta completar la verificación de campo del equipo y la instalación autorizada en Supabase. **Nunca presentar datos preliminares como publicación oficial UAGRM.**

---

## 1. Resumen del proyecto

- **Universidad:** Universidad Autónoma Gabriel René Moreno (UAGRM), Santa Cruz de la Sierra.
- **Materia / Grupo:** Sistemas de Información Geográfica (`INF442-SA`), **Grupo 18 — Campos deportivos**.
- **Repositorio:** https://github.com/GaboTex2004/SIG-Campos-Deportivos (rama de integración actual: `Antony`).
- **Naturaleza del producto:** aplicación web pública de **solo lectura** + pipeline GIS reproducible + esquema PostgreSQL/PostGIS propio compatible con ArcMap 10.8 / ArcGIS Pro y con el acuerdo de integración de los 22 grupos.

## 2. Arquitectura y requisitos

- **Contenedores permanentes (2):**
  - `frontend` (`127.0.0.1:5173`): React 18, TypeScript, Vite 5, Tailwind CSS 3, Leaflet 1.9, React Leaflet 4, diseño oscuro **Liquid Glass**, servido por Nginx con proxy `/api/` → `backend:8000`.
  - `backend` (`127.0.0.1:8000`): FastAPI, SQLAlchemy 2, psycopg 3, Pydantic. API estrictamente de solo lectura (`GET`), con modo `postgis` (producción/Supabase, fail-closed `503 SCHEMA_PENDING` si falta el esquema) y modo `geojson` (solo desarrollo, bloqueado en producción).
- **Servicio bajo demanda (1):**
  - `gis` (perfil Docker `tools`): Python 3.12, GeoPandas, Shapely, PyProj, Pyogrio, SQLAlchemy, psycopg. Ejecuta validación, clasificación, transformación, reconciliación, sincronización canónica, extracción Overpass, importación controlada y exportación ArcGIS.
- **Base de datos:** PostgreSQL 17 + PostGIS (Supabase Cloud externo, sin BD local permanente en Compose).
- **Requisitos locales:** Docker Desktop (con Docker Compose v2) y, para composición manual del plano impreso, ArcMap 10.8 o ArcGIS Pro / QGIS.

## 3. Instalación y ejecución con Docker

Desde `Proyecto/`:

```powershell
# 1. Validar configuración sin exponer secretos
docker compose config --quiet

# 2. Construir servicio GIS bajo demanda y regenerar fuente canónica Web + ArcGIS
docker compose --profile tools build gis
docker compose run --rm gis python scripts/sync_canonical.py

# 3. Levantar aplicación web en modo trabajo local (GeoJSON canónico)
$env:APP_ENV="development"
$env:DATA_SOURCE="geojson"
docker compose up -d --build
docker compose ps

# 4. Verificar salud y descarga del paquete ArcGIS
Invoke-RestMethod http://localhost:5173/api/health
Invoke-RestMethod http://localhost:8000/api/health/db
Invoke-RestMethod http://localhost:5173/api/cartografia/paquete-arcgis/info
```

Abrir la aplicación web en: `http://localhost:5173` (mapa base **OpenStreetMap** por defecto, con selector a **Esri Dark Gray** desde el control de capas).

## 4. Fuentes geográficas, procesamiento OSM, digitalización y reconciliación

- **Fuentes raw inmutables (nunca modificar):**
  1. `GIS/data/raw/campos_deportivos_osm_raw.geojson` — `515` elementos OSM ODbL (SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`).
  2. `GIS/data/raw/vallecito/campos_deportivos_vallecito_raw.geojson` — `19` polígonos OSM ODbL (SHA-256 `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a`).
  3. `GIS/data/raw/boundaries/limites_universitarios_osm_raw.geojson` — `3` límites referenciales OSM (`CAMPUS`, `CU`, `VALLECITO`, `OFICIAL=N`).
  4. `GIS/data/raw/access_paths/accesos_senderos_osm_raw.geojson` — `450` elementos OSM ODbL extraídos vía Overpass acotado a las 3 sedes (`32` accesos `Point` y `399` senderos/vías `LineString` candidatos en `GIS/data/review/access_paths/`, `0` confirmados).
- **Digitalización manual (Google Earth Pro):** `15` instalaciones en Campus y Ciudad Universitaria (`13` áreas + `2` edificios) registradas en `GIS/data/review/review_manifest.json` como `pendiente`. **Restricción legal documentada en `Docs/MATRIZ_REVISION_GEOGRAFICA.md`:** los términos de Google Earth Pro prohíben redistribuir vectores calcados como dataset independiente; por ello se mantiene la variante **100% OpenStreetMap ODbL (`25` polígonos)** completamente separada hasta decisión del docente/equipo.
- **Reconciliación (`41` origen → `30` únicas):** entre `26` candidatos espaciales OSM y `15` digitalizaciones existen `11` registros OSM solapados con `10` polígonos manuales (p. ej. *Estadio Universitario* consolidado en `CU-ESTADIO01` con `survey/CU-ESTADIO01`, `way/250692718` y `node/4062511758`, sin duplicar superficies). Resultado único conciliado: **`30` instalaciones** (`28` áreas + `2` edificios; `21` CU, `4` Campus, `5` El Vallecito).

## 5. Modelo geográfico mixto y sistemas de coordenadas

- **Geometrías reales por capa (sin inventar buffers ni anchos):**
  - `sede`, `area`, `edificio` → **`MultiPolygon`** (`EPSG:4326`).
  - `punto_interes` → **`Point`** (`EPSG:4326`).
  - `via` → **`LineString`** (`EPSG:4326`).
- **CRS de intercambio:** `EPSG:4326` (WGS 84) en GeoJSON, Shapefiles (`.prj` + `.cpg` UTF-8) y PostGIS.
- **Mediciones métricas:** superficies calculadas con **`WGS84 Geod`** (equivalente a PostGIS `ST_Area(geom::geography)`), más `AREA_UTM20` (`EPSG:32720`) de referencia; longitudes de vías con geodésica WGS84 (`longitud_m`). En ArcMap/ArcGIS Pro se recomienda proyectar el *Data Frame* a `EPSG:32720` (UTM Zona 20S) para escala gráfica en metros en el plano impreso.

## 6. Integración Web–ArcGIS, importación y exportación

- **Fuente canónica única:** `GIS/scripts/sync_canonical.py` genera `GIS/data/canonical/` y, desde exactamente esos mismos registros, los Shapefiles/CSV/GeoJSON/ZIP de `GIS/cartography/preliminar/` y `GIS/cartography/tabla_campos_deportivos/`.
- **Verificación de paridad en vivo:** `GIS/scripts/verify_consistency.py --api-url http://backend:8000/api/mapa/geojson?fuente=conciliado` comprueba `30/30` códigos y `3/3` límites con **`0` discrepancias** (`Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`).
- **Doble descarga clara en la web:**
  1. **Descargar paquete ArcGIS (.zip):** servido por FastAPI desde Python/GeoPandas (`/api/cartografia/paquete-arcgis.zip`), con validación anti-obsolescencia mediante `manifest_sha256` y `confirmed_fingerprint_sha256` para impedir descargar un ZIP definitivo desactualizado.
  2. **Descargar Shapefile (.zip)** (+ CSV y GeoJSON) en la pestaña *Datos locales*: exporta capas importadas/editadas en memoria del navegador (independientes de filtros y sin escritura a BD).
- **Retorno controlado al pipeline GIS:**
  - Revisión masiva del equipo vía CSV: `scripts/review.py import-csv --input data/review/plantilla_revision_equipo.csv [--dry-run]`.
  - Correcciones desde ArcMap/ArcGIS Pro: `scripts/review.py import-arcgis --input <capa.shp|.zip|.geojson> [--apply]` (dry-run por defecto, reproyección automática a `EPSG:4326`, sin auto-confirmar).

## 7. Base de datos PostGIS, seguridad RLS y Supabase

- Migraciones versionadas e idempotentes en `Database/migrations/`:
  - `001_sig_deportivo_schema.sql` (14 tablas, modelo mixto, GiST, triggers, vistas).
  - `002_seed_catalogos.sql` (catálogos deportivos y sedes).
  - `003_supabase_security_rls.sql` (RLS en las 14 tablas, `security_invoker=true` en 3 vistas, roles `sig_g18_readonly` y `sig_g18_importer` **sin `BYPASSRLS`**, políticas `grupo_id = 18` para importador, bloqueo de `carga`/`schema_version`/`v_control_calidad` y de filas pendientes a `PUBLIC`/`anon`/`authenticated`/`sig_g18_readonly`).
- Validado de extremo a extremo en PostGIS 17 local aislado (upsert, idempotencia, rollback, poda de obsoletos de `grupo_id = 18` sin afectar otros grupos y consultas reales FastAPI `DATA_SOURCE=postgis`).
- Procedimiento autorizado para instalar en Supabase: `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`.

## 8. Pruebas automatizadas

```powershell
docker compose run --rm gis python -m pytest -v
docker compose run --rm backend python -m pytest -v
docker build --target build -t sig-deportivo-frontend-test ./Frontend
docker run --rm sig-deportivo-frontend-test npm test
```

## 9. Inventario concreto de archivos para entregar al ingeniero

### A. Entregables definitivos (generar ÚNICAMENTE tras confirmar instalaciones con evidencia)
- `GIS/cartography/exports/paquete_arcgis_definitivo_uagrm_g18.zip` (contiene `areas.*`, `edificios.*`, `puntos_interes.*`, `vias.*`, `limites_universitarios[_ref].*`, `.shp/.shx/.dbf/.prj/.cpg`, `.csv`, `.geojson` y `export_provenance.json`).
- Plano cartográfico final en PDF/PNG exportado desde ArcMap 10.8 / ArcGIS Pro con los 10 elementos obligatorios (`Docs/GUIA_ARCGIS_ARCMAP_PRO.md` y `GIS/cartography/GUIA_PLANO_FINAL.md`).
- Instancia Supabase operativa con `GET /api/health/db` → `schema: "ready"` y datos confirmados cargados con `import_data.py --execute`.

### B. Entregables preliminares de trabajo (rotulados explícitamente como `PRELIMINAR`, NO oficiales)
- `GIS/cartography/preliminar/paquete_arcgis_preliminar_uagrm_g18.zip` (conciliado: `28` áreas + `2` edificios + `3` límites ref.).
- `GIS/cartography/preliminar/paquete_arcgis_osm_only_preliminar_uagrm_g18.zip` (variante 100% OSM ODbL: `25` polígonos + `3` límites ref.).
- `GIS/cartography/tabla_campos_deportivos/campos_deportivos_combinados_arcgis.zip` (`30` polígonos unificados).
- `GIS/data/review/access_paths/candidatos_accesos_osm_work.shp` (`32` puntos) y `candidatos_senderos_osm_work.shp` (`399` líneas) — candidatos OSM pendientes de selección/verificación.
- `GIS/data/review/plantilla_revision_equipo.csv` y `GIS/data/review/revision_instalaciones_equipo.html`.

### C. Código fuente y documentación técnica
- Código fuente completo del repositorio (`Frontend/`, `Backend/`, `GIS/`, `Database/`, `docker-compose.yml`).
- `README.md`, `MEMORIA.md`, `THIRD_PARTY_NOTICES.md`, `LICENSES/`.
- `Docs/MATRIZ_REVISION_GEOGRAFICA.md` (análisis de 30 instalaciones, evidencia pública y licencias).
- `Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md` (paridad `30/30` códigos + `3/3` límites, `0` discrepancias).
- `Docs/GUIA_ARCGIS_ARCMAP_PRO.md` y `GIS/cartography/GUIA_PLANO_FINAL.md`.
- `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md` y `Database/migrations/001..003*.sql`.
- `Docs/GUIA_ENTREGA_FINAL.md` (este documento) y `Docs/GUIA_DEMOSTRACION.md`.

## 10. Bloqueadores pendientes que requieren intervención del equipo

1. Completar verificación de campo/evidencia en `GIS/data/review/plantilla_revision_equipo.csv` (incluyendo resolución de `CAMPUS-POLI01` vs *Cancha Municipal* y descarte de piscinas/canchas externas) y confirmar con el docente la fuente definitiva (100% OSM vs. combinada).
2. Seleccionar y confirmar los accesos (`Point`) y senderos (`LineString`) reales a partir de `GIS/data/review/access_paths/` (o digitalizar los faltantes).
3. Autorizar y ejecutar la instalación de `001`–`003` en Supabase y la carga controlada `import_data.py --execute`.
4. Ejecutar `sync_canonical.py --dataset confirmado` y componer/exportar el plano cartográfico PDF definitivo en ArcMap 10.8 / ArcGIS Pro.
5. Realizar la validación visual final en navegador real y el ensayo de defensa (`Docs/GUIA_DEMOSTRACION.md`).

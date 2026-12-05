# Estado de implementación — 2026-12-05 (Cierre operativo y académico)

> **Rama activa:** `Antony` (base publicada en `c4bc1c6`, con la integración de `origin/sebas` ya confirmada; `0` commits posteriores en `origin/sebas`).

## 1. Implementado y verificado en ejecución

- **Infraestructura Docker:**
  - `docker compose config --quiet` validado (`exit 0`).
  - Contenedores permanentes `frontend` (`127.0.0.1:5173`) y `backend` (`127.0.0.1:8000`) construidos y saludables (`Up (healthy)`), verificados tanto en `DATA_SOURCE=geojson` (modo local de trabajo) como en `DATA_SOURCE=postgis` (fail-closed `503 SCHEMA_PENDING` contra Supabase sin esquema y `200 OK` real contra PostGIS 17 local aislado).
  - Proxy Nginx `/api/` → `backend:8000` verificado (`GET http://localhost:5173/` → `200 OK`, `GET http://localhost:5173/api/health` → `200 OK`, `GET http://localhost:8000/api/health/db` → `postgis: true, schema: "pending"`).
  - Servicio bajo demanda `gis` (`profile: tools`) operativo con GeoPandas 1.0.1, Shapely 2.0.6, PyProj 3.7.0, Pyogrio 0.10.0, SQLAlchemy 2.0.36 y psycopg 3.2.3.

- **Frontend integrado (`Antony` + `sebas`):**
  - **Interfaz Liquid Glass oscura (`100dvh`):** dock flotante colapsable, búsqueda Spotlight (`/` / `Ctrl+K`), chips de filtros, controles flotantes (`MapControls`), ficha flotante (`SportsDetails`), leyenda compacta (`MapLegend`) y panel inferior desplegable (`AttributesSheet`) con pestañas *Instalaciones* y *Datos locales*.
  - **Selector de mapa base:** **OpenStreetMap predeterminado** (sin etiquetas Esri superpuestas) + alternativa **Esri Dark Gray** intercambiable con atribución sincronizada y contraste `.basemap-osm`.
  - **Estabilidad cartográfica y filtros:** estado único de sede (`CAMPUS`, `CU`, `VALLECITO`, `Ver todas`), aislamiento estricto de límites (`filterBoundariesBySede`), encuadre unificado sin saltos (`computeViewportForState`), filtros facetados sin borrado automático, halos con firma por contenido (`buildHaloSignature`), geolocalización sin saltos de sede, procedencia diferenciada `osm` vs `digitalizacion_manual` (sin enlaces falsos `openstreetmap.org/survey/...`), filtro por fuente (`conciliado` 30, `osm` 26, `digitalizacion_manual` 15, `todos` 41) y doble exportación visible (*Descargar paquete ArcGIS (.zip)* y *Descargar Shapefile (.zip)* + CSV/GeoJSON en *Datos locales*).

- **Preparación de inventario, fuentes públicas, licencias y kit de revisión del equipo (`Docs/` + `GIS/`):**
  - **Matriz geográfica completa (`Docs/MATRIZ_REVISION_GEOGRAFICA.md`):** revisa individualmente las **30 instalaciones únicas conciliadas** con fuentes públicas verificadas (`HTTP 200` en `uagrm.edu.bo/udigital/localizacion`, noticias UAGRM y `openstreetmap.org`), clasificando `16` instalaciones con respaldo institucional/OSM listas para confirmar tras foto/acta, `1` conflicto sin resolver (`CAMPUS-POLI01` vs OSM `way/310141580` *Cancha Municipal*, `operator=gobierno`), `7` propuestas de descarte (`CU-PISC01..06` + `CAMPUS-EXT-CANCHA01`) y `6` externas a verificar/descartar (`CU-EXT-CANCHA01..03` + `VAL-EXT-CANCHA01..03`). Incluye análisis legal formal de términos de Google Earth Pro vs. OpenStreetMap ODbL y compatibilidad con el acuerdo de los 22 grupos.
  - **Kit editable para el equipo (`GIS/scripts/review.py`):** nueva opción `generate-review-kit` y soporte español + `--dry-run` en `import-csv`, generando `GIS/data/review/plantilla_revision_equipo.csv` (dry-run validado: `30` filas, `0` errores, `0` auto-confirmaciones sin evidencia) y `GIS/data/review/revision_instalaciones_equipo.html`.

- **Extracción Overpass específica de accesos (`Point`) y senderos (`LineString`):**
  - `GIS/scripts/extract_access_paths.py` ejecutado contra Overpass API acotado exclusivamente a las 3 sedes UAGRM (`+60 m`), generando fuente raw inmutable `GIS/data/raw/access_paths/accesos_senderos_osm_raw.geojson` (`450` elementos, SHA-256 `738f0ce0...`) y consulta `overpass_access_paths.ql`.
  - Capas de trabajo clasificadas en `GIS/data/review/access_paths/` (todas en estado `pendiente`, `0` confirmadas, `0` geometrías inválidas):
    - **`32` puntos candidatos de acceso (`Point`)** (`26` a `≤ 150 m` de instalaciones deportivas: `24` CU, `6` Campus, `2` Vallecito) en GeoJSON, CSV y Shapefile (`candidatos_accesos_osm_work.shp`).
    - **`399` tramos candidatos de senderos/vías (`LineString`)** con longitud geodésica real `LONG_M` (`360` a `≤ 150 m`: `245` CU, `125` Campus, `29` Vallecito) en GeoJSON, CSV y Shapefile (`candidatos_senderos_osm_work.shp`).
    - Guía de selección y confirmación: `GIS/data/review/access_paths/GUIA_ACCESOS_Y_SENDEROS.md`.

- **Unificación Web ↔ ArcGIS, protección anti-obsolescencia y verificación en ArcGIS Desktop 10.8:**
  - `GIS/scripts/sync_canonical.py` mantiene la fuente canónica (`GIS/data/canonical/`) y genera los Shapefiles/CSV/GeoJSON/ZIP en `GIS/cartography/preliminar/` y `tabla_campos_deportivos/` con áreas en `WGS84 Geod` y `AREA_UTM20` (`EPSG:32720`).
  - **Paridad en vivo verificada:** `verify_consistency.py --api-url http://backend:8000/api/mapa/geojson?fuente=conciliado` → **`status: "consistent"`, `30/30` códigos y `3/3` límites, `0` discrepancias** (`Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`).
  - **Validación anti-obsolescencia (`export_data.py` + `arcgis_package.py`):** `export_provenance.json` registra `confirmed_total`, `dataset_variant`, `manifest_sha256` y `confirmed_fingerprint_sha256`. El backend verifica vigencia contra `review_manifest.json` y `transformed_confirmed.geojson`, rechazando ZIPs definitivos desactualizados (`503 PACKAGE_STALE` en producción) y garantizando coherencia entre variante `conciliado` y `osm`. `sync_canonical.py --dataset confirmado` falla cerrado (`exit 1`) mientras haya `0` confirmados.
  - **Validación directa con ArcGIS Desktop 10.8 local (`ArcPy`, licencia `ArcInfo 10.8`):** los **7 Shapefiles** (`areas_preliminar.shp` [28], `edificios_preliminar.shp` [2], `limites_universitarios_ref.shp` [3], `areas_osm_only_preliminar.shp` [25], `campos_deportivos_combinados.shp` [30], `candidatos_accesos_osm_work.shp` [32 `Point`], `candidatos_senderos_osm_work.shp` [399 `Polyline`]) fueron abiertos y validados con `arcpy.CheckGeometry_management`: todos en `GCS_WGS_1984 (EPSG:4326)`, acentos UTF-8 intactos y **`0` errores geométricos**.

- **Modelo SQL, seguridad RLS real sin `BYPASSRLS`, importador y validación PostGIS 17 E2E:**
  - `Database/migrations/001_sig_deportivo_schema.sql`, `002_seed_catalogos.sql` y `003_supabase_security_rls.sql` (endurecida) crean 14 tablas con modelo mixto (`MultiPolygon`/`Point`/`LineString`), 5 índices GiST, 3 vistas con `security_invoker = true`, RLS habilitado en las 14 tablas y roles `sig_g18_readonly` y `sig_g18_importer` **sin `BYPASSRLS`** (`rolbypassrls = false`), políticas `USING (grupo_id = 18) WITH CHECK (grupo_id = 18)` para el importador y bloqueo de `carga`/`schema_version`/`v_control_calidad` y filas pendientes a `PUBLIC`/`anon`/`authenticated`/`sig_g18_readonly`. Procedimiento actualizado en `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`.
  - `GIS/scripts/import_data.py` incorpora poda controlada de obsoletos (`prune_stale=True`) acotada estrictamente a `grupo_id = 18` para eliminar registros revertidos/descartados sin tocar otros grupos.
  - **Prueba E2E real ejecutada en PostGIS 17 local aislado (`postgis/postgis:17-3.5-alpine`, eliminado al finalizar):** migraciones idempotentes x2, verificación RLS/permisos negativos y positivos, ciclo `review → classify → transform → import_data (dry-run + execute como sig_g18_importer) → idempotencia → rollback → actualización + poda de vía revertida sin alterar grupo_id=2`, consumo real de **FastAPI en `DATA_SOURCE=postgis` como `sig_g18_readonly`** (`schema: "ready"`, 0 fugas de pendientes) y exportación Shapefile definitiva verificada con GeoPandas.
  - **Diagnóstico Supabase vivo (solo lectura, sin escrituras remotas):** TLS activo (`PostgreSQL 17.12`), `postgis: true`, `public` con `0` tablas (`schema: "pending"`).

- **Documentación de entrega y defensa (`Docs/`):**
  - Creados `Docs/GUIA_ENTREGA_FINAL.md` (entregables definitivos vs. preliminares vs. documentación) y `Docs/GUIA_DEMOSTRACION.md` (guion de 13 pasos, glosario SIG y preguntas frecuentes sustentadas).

- **Pruebas automatizadas ejecutadas (2026-12-05 — 48/48 en verde):**
  - **GIS (`pytest -v`):** **21/21 aprobadas** (incluyendo kit CSV español/dry-run, conversor/clasificador Overpass de accesos y senderos, `sync_canonical`, exportación definitiva con límites/ZIP e `import-arcgis`).
  - **Backend (`pytest -v`):** **11/11 aprobadas** (incluyendo rechazo de ZIP definitivo obsoleto por cambio de manifiesto/confirmados/variante y guardia en producción).
  - **Frontend (`tsc --noEmit && vite build` + `vitest run`):** **16/16 aprobadas**.

## 2. Conteos reales verificados (sin mezclar conceptos)

| Concepto | Cantidad | Detalle / Fuente |
|---|---:|---|
| Registros OSM deportivos raw principal (inmutable) | 515 | `SHA-256 c1524f39...` (`507 Polygon`, `7 Point`, `1 LineString`, 0 inválidos) |
| Registros OSM deportivos El Vallecito (inmutable) | 19 | `SHA-256 892930c3...` (`19 Polygon`, 0 duplicados) |
| Total OSM deportivo deduplicado evaluado | 534 | `spatial_selection_report.json` |
| Límites universitarios candidatos (OSM no oficiales) | 3 | `CAMPUS`, `CU`, `VALLECITO` (`OFICIAL=N`) |
| Candidatos espaciales OSM deportivos (`≤ 150 m`) | 26 | 13 `contenido` + 13 `cercano` (18 CU, 3 Campus, 5 El Vallecito) |
| Instalaciones digitalizadas manualmente (Google Earth Pro) | 15 | 13 `area` + 2 `edificio` (12 CU, 3 Campus; todas `pendiente`) |
| Registros brutos combinados deportivos (OSM + digitalización) | 41 | 26 OSM + 15 digitalizadas (11 OSM solapan 10 polígonos manuales) |
| **Instalaciones deportivas únicas conciliadas (trabajo)** | **30** | **15 digitalizadas + 15 OSM adicionales** (28 `area` + 2 `edificio`; 21 CU, 4 Campus, 5 Vallecito) |
| Variante exclusivamente OSM deportiva (polígonos únicos) | 25 | Sin trazados Google Earth Pro (ODbL limpio) |
| Extracción Overpass accesos y senderos (raw inmutable) | 450 | `SHA-256 738f0ce0...` (3 sedes UAGRM + 60 m) |
| Candidatos OSM de accesos (`Point`, trabajo `pendiente`) | 32 | `26` a `≤ 150 m` de instalaciones (`24` CU, `6` Campus, `2` Vallecito) |
| Candidatos OSM de senderos/vías (`LineString`, trabajo `pendiente`) | 399 | `360` a `≤ 150 m` (`245` CU, `125` Campus, `29` Vallecito; `LONG_M` geodésica) |
| **Instalaciones / accesos / senderos confirmados con evidencia** | **0** | `review_manifest.json` |
| **Instalaciones descartadas** | **0** | `review_manifest.json` (7 propuestas claras + 6 a verificar en `MATRIZ_REVISION_GEOGRAFICA.md`) |

## 3. Bloqueadores pendientes (requieren trabajo del equipo o autorización externa)

1. **Verificación de campo y decisión de licencia:** documentar evidencia verificable (foto/acta) en `GIS/data/review/plantilla_revision_equipo.csv`, resolver `CAMPUS-POLI01` vs *Cancha Municipal*, descartar las piscinas/canchas externas y definir con el docente si la entrega final será 100% OSM (ODbL) o combinada.
2. **Selección y confirmación de accesos (`Point`) y senderos (`LineString`):** filtrar y confirmar los accesos y recorridos reales desde `GIS/data/review/access_paths/` (o digitalizar los faltantes).
3. **Instalación y carga autorizada en Supabase:** ejecutar `001`–`003` en Supabase y, tras confirmar instalaciones, correr `import_data.py --execute` con autorización y verificar `/api/health/db` → `schema: "ready"`.
4. **Exportación definitiva y maquetación del plano PDF:** ejecutar `sync_canonical.py --dataset confirmado` y componer/exportar el plano final en ArcMap 10.8 (no generado aún como PDF; solo existen Shapefiles verificados y guías).
5. **Validación visual interactiva en navegador real:** recorrer el checklist de `http://localhost:5173` en Chrome/Edge y realizar ensayo de defensa con `Docs/GUIA_DEMOSTRACION.md`.

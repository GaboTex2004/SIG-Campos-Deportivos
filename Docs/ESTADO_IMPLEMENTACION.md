# Estado de implementación — 2026-12-04 (Correcciones verificadas)

## 1. Implementado y verificado en ejecución

- **Infraestructura Docker:**
  - `docker compose config --quiet` validado (`exit 0`).
  - Contenedores permanentes `frontend` (`:5173`) y `backend` (`:8000`) construidos y saludables (`Up (healthy)`).
  - Proxy Nginx `/api/` → `backend:8000` verificado (`GET http://localhost:5173/api/health` → `200 OK`).
  - Servicio bajo demanda `gis` (`profile: tools`) construido con GeoPandas 1.0.1, Shapely 2.0.6, PyProj 3.7.0, Pyogrio 0.10.0, SQLAlchemy 2.0.36 y psycopg 3.2.3.
- **Procesamiento GIS real (`GIS/`):**
  - Integridad del archivo raw verificada: SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`.
  - `validate.py` ejecutado con Shapely 2.0.6 real: **515 elementos válidos, 0 inválidos, 0 duplicados** (`507 Polygon`, `7 Point`, `1 LineString`). `validation_report.json` actualizado con resultados reales.
  - **Corregido bug de sobrescritura en `classify.py`:** ahora lee `GIS/data/review/review_manifest.json` sin borrar revisiones humanas y separa `classified.geojson`, `candidates.geojson`, `confirmed.geojson`, `discarded.geojson` y `rejected.geojson`.
  - **Flujo de revisión humana (`scripts/review.py`):** soporta `init`, `set`, `list`, `import-csv`, geometrías digitalizadas manualmente con validación Shapely, y `prepare-qgis` (capas de trabajo en `GIS/data/review/qgis_work/` + previsualización interna `GIS/data/review/preview_candidatos_trabajo.html` claramente identificada como no publicada).
  - `transform.py`: modelo mixto. Promueve `Polygon -> MultiPolygon` solo en `area`/`edificio` preservando anillos/agujeros; `punto_interes` exige `Point` y `via` exige `LineString`. Calcula `area_m2` con `pyproj.Geod(ellps="WGS84")` en polígonos confirmados y `longitud_m` en vías confirmadas. No se inventan buffers ni anchos. El dry-run del importador exige la geometría correcta por capa.
  - `export_data.py`: soporta exportación separada por capa (`area`, `edificio`, `punto_interes`, `via`) en GeoJSON, CSV y Shapefile (`EPSG:4326`, `.shp/.shx/.dbf/.prj/.cpg`, campos <= 10 caracteres conforme plantilla ArcMap) + `export_provenance.json`; rechaza exportaciones vacías o sin evidencia.
  - Guía cartográfica para plano final creada en `GIS/cartography/GUIA_PLANO_FINAL.md`.
  - `reconcile_osm.py`: informe de auditoría OSM vs digitalización en `GIS/data/review/digitized/osm_reconciliation_report.{json,md}` (coincidencia referencial, no confirma pertenencia).
  - Pruebas GIS (`pytest -q`): **13/13 aprobadas**.
- **Supabase (diagnóstico de solo lectura):**
  - Conexión TLS operativa (`SELECT 1` exitoso, `default_transaction_read_only=on`).
  - PostgreSQL `17.12` con **PostGIS habilitado** (`GET /api/health/db` → `status: "ok"`, `postgis: true`, `schema: "pending"`).
  - Esquema `public` con **0 tablas** (`SCHEMA_PENDING` sigue bloqueando consultas de datos). Informe detallado en `Database/DIAGNOSTICO_SCHEMA_PENDIENTE.md`.
- **Selección espacial real, El Vallecito, superficies preliminares y modo local (cierre Día 1):**
  - **Extracción El Vallecito (`scripts/extract_vallecito.py`):** ejecutada contra Overpass (`maps.mail.ru` mirror) para bbox `(-17.703, -63.152, -17.692, -63.138)` → `GIS/data/raw/vallecito/campos_deportivos_vallecito_raw.geojson` (`19` elementos OSM, SHA-256 `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a`), conservando intacto el raw original (`515` elementos, SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`).
  - **Selección espacial deduplicada (`spatial_select.py --buffer-m 150`):** sobre 534 elementos OSM (0 duplicados, 0 inválidos) y 3 límites candidatos (`way/165843591` Campus, `way/326801503` Ciudadela, `way/352339564` El Vallecito) → **26 candidatos espaciales** (`13 contenido`, `0 intersectado`, `13 cercano`, `508 exterior`; 21 Campus/CU + 5 El Vallecito). Calcula `area_m2_preliminar` en `EPSG:32720` solo sobre polígonos (`null` para puntos) y no autoclasifica `sports_centre` como edificio.
  - **Auditoría de duplicados (`Docs/AUDITORIA_DUPLICADOS_GIS.md`):** confirmó que `way/1210825968` y `way/1210825969` son dos canchas paralelas contiguas distintas (`0.0 m²` de intersección, `9.61 m` de separación, `1175.94 m²` cada una), que `way/250692718` (`7122.07 m²`) cubre al punto `node/4062511758` (*Estadio Universitario*), y que `way/310141580` (*Cancha Municipal*, `operator=gobierno`, `building=unknown`) requiere verificación institucional.
  - **Digitalización Google Earth (2026-12-04):** 15 instalaciones únicas de Campus/CU (13 `area` + 2 `edificio`) convertidas a `MultiPolygon` EPSG:4326, válidas, sin autointersecciones ni solapes (117,26–8 922,33 m²). Marcadas como `pendiente` en `review_manifest.json` (sin `evidence`/`verified_at`); 0 confirmadas. Informe: `GIS/data/review/digitized/campus_modulos_15_informe.md`. Reconciliación referencial OSM: `osm_reconciliation_report.md` (no confirma pertenencia).
  - **Búsqueda, filtros y mapa (`Frontend/`):** diccionario bilingüe ES/EN centralizado (`searchDictionary.ts`), búsqueda multi-palabra sin colisión entre Campus y Ciudad Universitaria, filtros facetados por sede/deporte/categoría/capa/estado, controlador único de viewport sin zoom inesperado ni geometrías duplicadas, tabla y fichas con OSM ID, superficie preliminar y enlace a OpenStreetMap.
  - **Seguridad y despliegue para compañeros:** puertos Docker vinculados por defecto a `127.0.0.1` (`BIND_HOST=127.0.0.1`), guía `Docs/GUIA_COMPANEROS.md`, script `iniciar-local.ps1`, `Docs/RESUMEN_PROYECTO.md` y `Docs/PENDIENTES_ENTREGA.md`.
- **Backend (`Backend/`):**
  - `GET /api/health/db` informa estado real de PostGIS (`true`) y tablas faltantes (`schema: "pending"`, `missing_tables: [...]`).
  - Repositorios parametrizados PostGIS preparados y probados con sesión simulada para `/api/areas`, `/api/areas/{codigo}`, `/api/edificios`, `/api/puntos-interes`, `/api/vias`, `/api/sedes`, `/api/catalogos`, `/api/leyenda` y `/api/mapa/geojson`.
  - Compuerta de seguridad `require_schema` activa: contra Supabase sin esquema propio, todos los endpoints de datos siguen fallando cerrado con `503 SCHEMA_PENDING`.
  - Áreas devuelven `sports` desde `area_deporte`/`deporte`; el modo local usa `_normalized.sports`. La API acepta `deporte` (código del catálogo o alias como `futsal`) y filtra áreas por `area_deporte` tanto en PostGIS como en modo local. `REQUIRED_SCHEMA_TABLES` incluye `deporte` y `area_deporte`.
  - Pruebas Backend (`pytest -q`): **7/7 aprobadas** (incluye solo lectura, redacción de secretos, validación de filtros, `SCHEMA_PENDING` y pruebas completas de contrato GeoJSON/404/catálogos).
- **Frontend (`Frontend/`):**
  - `package-lock.json` presente y `npm ci` + `tsc --noEmit && vite build` verificados en Docker.
  - Integración multi-capa con `/api/mapa/geojson` y 4 capas independientes con `LayersControl.Overlay`: *Campos deportivos*, *Edificios deportivos*, *Accesos y puntos de interés* y *Senderos y vías*.
  - Leyenda dinámica con colores del catálogo propio, filtros por capa/sede/tipo/texto sincronizados con mapa, tabla y ficha, centrado de mapa al seleccionar filas y atribución OpenStreetMap preservada.
  - Pruebas Frontend (`vitest run`): aprobadas.

## 2. Conteos reales actuales (OSM + selección espacial + revisión)

| Categoría | Cantidad |
|---|---:|
| Total OSM raw original (Campus / CU / entorno central) | 515 |
| Total OSM extracción El Vallecito | 19 |
| Total deduplicado evaluado (0 duplicados, 0 inválidos OGC) | 534 |
| Límites universitarios candidatos (OSM no oficiales) | 3 (`way/165843591`, `way/326801503`, `way/352339564`) |
| Candidatos espaciales totales (`contenido` + `cercano` <= 150 m) | 26 (21 Campus/CU + 5 El Vallecito) |
| Candidatos `contenido` | 13 (11 Campus/CU + 2 El Vallecito) |
| Candidatos `intersectado` | 0 |
| Candidatos `cercano` (<= 150 m) | 13 (10 Campus/CU + 3 El Vallecito) |
| Elementos `exterior` | 508 |
| Confirmados con evidencia | 0 |
| Descartados | 0 |
| Instalaciones digitalizadas (pendientes) | 15 (13 `area` + 2 `edificio`) |

## 3. Bloqueadores y trabajo pendiente

1. **Esquema propio PostGIS (Grupo 18):** PostGIS ya está habilitado en Supabase. El SQL está versionado (`001` esquema con modelo mixto, `002` catálogos) y se aplicó dos veces en un PostGIS 16 local (idempotente, `v_mapa` con `area_m2`/`longitud_m`/`deportes`). **Decisión 2026-12-03:** no se depende del SQL del Grupo 2 y no se instala en Supabase hasta autorización expresa.
2. **Evidencia UAGRM:** Hay 15 instalaciones de Campus/CU digitalizadas y pendientes. Falta evidencia verificable (acta, foto o documento) para confirmarlas; además faltan accesos y senderos con geometría real (`LineString`). El Grupo 18 declara que el conjunto es completo y de la UAGRM, pero esa declaración no sustituye la evidencia exigida por `AGENTS.md`.
3. **Importador `--execute`:** implementado y probado en PostGIS local (transacción única, upsert idempotente por `codigo`, `area_deporte`, `carga`, rollback). La ejecución contra Supabase sigue bloqueada hasta autorización expresa; requiere `DATABASE_URL` y `SIG_ALLOW_DB_WRITE=1`.
4. **Exportación y plano definitivo:** `export_data.py` está listo y probado en fixtures, pero no se declarará entrega cartográfica completa hasta contar con registros reales confirmados y elaborar el plano en ArcMap/QGIS.
5. **Prueba visual interactiva en navegador con datos reales:** Se verificó HTTP `200 OK` del frontend y el bundle construido; la inspección visual interactiva en navegador con datos reales UAGRM queda pendiente de contar con datos confirmados cargados y un navegador interactivo.

# Estado de implementación — 2026-12-02 (Continuidad verificada)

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
  - `transform.py`: preserva anillos/agujeros al promover `Polygon -> MultiPolygon`, mantiene `Point` y `LineString` sin fabricar áreas ficticias, calcula `area_m2` / `longitud_m` con `pyproj.Geod(ellps="WGS84")` únicamente sobre registros confirmados.
  - `export_data.py`: soporta exportación separada por capa (`area`, `edificio`, `punto_interes`, `via`) en GeoJSON, CSV y Shapefile (`EPSG:4326`, `.shp/.shx/.dbf/.prj/.cpg`, campos <= 10 caracteres conforme plantilla ArcMap) + `export_provenance.json`; rechaza exportaciones vacías o sin evidencia.
  - Guía cartográfica para plano final creada en `GIS/cartography/GUIA_PLANO_FINAL.md`.
  - Pruebas GIS (`pytest -q`): **7/7 aprobadas**.
- **Supabase (diagnóstico de solo lectura):**
  - Conexión TLS operativa (`SELECT 1` exitoso, `default_transaction_read_only=on`).
  - PostgreSQL `17.12`. PostGIS `3.3.7` y pgRouting `3.4.1` disponibles pero **no instalados** (`installed_version: null`).
  - Esquema `public` con **0 tablas**. Informe detallado en `Database/DIAGNOSTICO_SCHEMA_PENDIENTE.md`.
- **Backend (`Backend/`):**
  - `GET /api/health/db` informa estado real de PostGIS y tablas faltantes (`schema: "pending"`, `postgis: false`, `missing_tables: [...]`).
  - Repositorios parametrizados PostGIS preparados y probados con sesión simulada para `/api/areas`, `/api/areas/{codigo}`, `/api/edificios`, `/api/puntos-interes`, `/api/vias`, `/api/sedes`, `/api/catalogos`, `/api/leyenda` y `/api/mapa/geojson`.
  - Compuerta de seguridad `require_common_schema` activa: contra Supabase sin esquema oficial, todos los endpoints de datos siguen fallando cerrado con `503 SCHEMA_PENDING`.
  - Pruebas Backend (`pytest -q`): **6/6 aprobadas** (incluye solo lectura, redacción de secretos, validación de filtros, `SCHEMA_PENDING` y pruebas completas de contrato GeoJSON/404/catálogos).
- **Frontend (`Frontend/`):**
  - `package-lock.json` presente y `npm ci` + `tsc --noEmit && vite build` verificados en Docker.
  - Integración multi-capa con `/api/mapa/geojson` y 4 capas independientes con `LayersControl.Overlay`: *Campos deportivos*, *Edificios deportivos*, *Accesos y puntos de interés* y *Senderos y vías*.
  - Leyenda dinámica con colores del catálogo común, filtros por capa/sede/tipo/texto sincronizados con mapa, tabla y ficha, centrado de mapa al seleccionar filas y atribución OpenStreetMap preservada.
  - Pruebas Frontend (`vitest run`): aprobadas.

## 2. Conteos reales actuales (OSM + revisión)

| Categoría | Cantidad |
|---|---:|
| Total OSM raw | 515 |
| Válidos OGC (Shapely) | 515 |
| Rechazados por geometría/duplicado | 0 |
| Candidatos nominales UAGRM pendientes | 1 (`node/4062511758`, Estadio Universitario — `Point`) |
| Pendientes totales | 515 |
| Confirmados con evidencia | 0 |
| Descartados | 0 |
| Levantamientos manuales agregados | 0 |

## 3. Bloqueadores y trabajo pendiente

1. **SQL común oficial (Grupo 2 — Rectorado 2):** Falta recibir el script SQL definitivo, habilitar PostGIS y crear las tablas en Supabase previa autorización expresa del usuario.
2. **Levantamiento y evidencia UAGRM:** Falta confirmar pertenencia en campo/fuentes institucionales y digitalizar polígonos reales de canchas, edificios deportivos, accesos y senderos mediante `scripts/review.py`.
3. **Importador `--execute`:** Permanece intencionalmente bloqueado en `import_data.py` hasta que el esquema común esté instalado y validado en Supabase y exista autorización expresa de escritura.
4. **Exportación y plano definitivo:** `export_data.py` está listo y probado en fixtures, pero no se declarará entrega cartográfica completa hasta contar con registros reales confirmados y elaborar el plano en ArcMap/QGIS.
5. **Prueba visual interactiva en navegador con datos reales:** Se verificó HTTP `200 OK` del frontend y el bundle construido; la inspección visual interactiva en navegador con datos reales UAGRM queda pendiente de contar con datos confirmados cargados y un navegador interactivo.

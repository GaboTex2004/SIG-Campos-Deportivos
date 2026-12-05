# Estado de implementación — 2026-12-05 (Consolidación final verificada)

## 1. Implementado y verificado en ejecución

- **Infraestructura Docker:**
  - `docker compose config --quiet` validado (`exit 0`).
  - Contenedores permanentes `frontend` (`127.0.0.1:5173`) y `backend` (`127.0.0.1:8000`) construidos y saludables (`Up (healthy)`), probados tanto en `DATA_SOURCE=postgis` (fail-closed `503 SCHEMA_PENDING`) como en `DATA_SOURCE=geojson` (modo local de trabajo).
  - Proxy Nginx `/api/` → `backend:8000` verificado (`GET http://localhost:5173/api/health` → `200 OK`, `GET http://localhost:8000/docs` → `200 OK`).
  - Servicio bajo demanda `gis` (`profile: tools`) construido con GeoPandas 1.0.1, Shapely 2.0.6, PyProj 3.7.0, Pyogrio 0.10.0, SQLAlchemy 2.0.36 y psycopg 3.2.3.

- **Corrección crítica de mapa, sedes, límites y filtros (`Frontend/` + `Backend/`):**
  - **Estado único de sede:** los botones superiores (`CAMPUS`, `CU`, `VALLECITO`, `Ver todas`) y el selector lateral `Sede / Recinto` comparten un único estado `sede` con indicación visual (`aria-pressed` y estilo activo).
  - **Aislamiento estricto de límites:** `filterBoundariesBySede` en el frontend y el filtro `sede` en `local_geojson.py` muestran únicamente el límite correspondiente a la sede activa (`CU` → solo `CU`; `CAMPUS` → solo `CAMPUS`; `VALLECITO` → solo `VALLECITO`; `Ver todas` → los 3 límites).
  - **Encuadre unificado sin saltos ni vista excesiva de Santa Cruz:** `computeViewportForState` centraliza el viewport; cuando una combinación no tiene resultados (ej. `VALLECITO + Básquet`) o la capa pendiente está oculta, muestra mensaje claro sin borrar los filtros del usuario y encuadra exclusivamente el límite de la sede seleccionada.
  - **Opciones facetadas consistentes:** deporte y categoría se recalculan para la sede activa conservando visible con `(0)` un filtro ya seleccionado sin eliminarlo automáticamente.
  - **Capa importada explícitamente independiente:** el visor/editor local informa que es independiente de los filtros de sede/deporte, se mantiene solo en memoria del navegador y puede ocultarse o quitarse sin alterar los datos del proyecto.
  - **Limpieza visual:** eliminado el prefijo duplicado `MODO DE TRABAJO LOCAL (GeoJSON)`, diferenciación visual entre candidatos OSM y digitalizaciones manuales, tooltips compactos y contadores transparentes.

- **Corrección de procedencia de fuentes y reconciliación (`Backend/` + `GIS/`):**
  - **`local_geojson.py` corregido:** distingue `osm`, `digitalizacion_manual`, `levantamiento_campo` e `institucional`. Los 15 registros digitalizados conservan su `codigo` propio (`CAMPUS-CANCHA01`, `CU-ESTADIO01`, etc.), `nombre`, `sede`, categoría real (`ESTADIO`, `CANCHA`, `EDIFICIO_DEPORTIVO`, `ESTACION_FITNESS`, `CENTRO_DEPORTIVO`), `area_m2_preliminar` y notas; jamás generan `osm_url` para `survey/...` ni asignan `survey/...` a `osm_id`.
  - **Separabilidad de fuentes:** filtro por fuente disponible en interfaz y API (`?fuente=conciliado`, `?fuente=osm`, `?fuente=digitalizacion_manual`, o todos los registros de origen) sin borrar ni modificar archivos originales.
  - **Inventario depurado conciliado (`GIS/scripts/build_combined_table.py`):** genera `GIS/data/review/inventario_trabajo_conciliado.{csv,geojson,json}` (**30 instalaciones únicas**, sin duplicados ni áreas sumadas; *Estadio Universitario* consolidado en `CU-ESTADIO01` documentando `survey/CU-ESTADIO01`, `way/250692718` y `node/4062511758`) y la variante 100% OpenStreetMap `GIS/data/review/inventario_trabajo_osm_only.{csv,geojson}` (**25 polígonos OSM únicos**).
  - **Revisión de accesos y senderos en OSM existente:** verificado sobre los 534 elementos OSM que existen **0 entradas (`punto_interes`)** y **0 senderos deportivos (`via`)** vinculados a UAGRM; documentado en `GIS/cartography/GUIA_PLANO_FINAL.md` (ya sin instrucciones obsoletas de huella poligonal para puntos/vías).

- **Importación, tabla de atributos y exportación cartográfica (`Frontend/` + `GIS/`):**
  - **Visor/editor de tablas en navegador:** mantiene carga de `.zip`, `.shp + .dbf + .prj + .cpg`, `.geojson` y tabla preliminar conciliada; edición en celda/ficha, adición de columnas, borrado de filas temporales y descarga de CSV y GeoJSON (con aviso explícito de que no modifica la BD).
  - **Nuevo botón `Descargar Shapefile (.zip)` en web (`Frontend/src/shared/utils/shapefileExport.ts`):** implementada exportación pura en TypeScript sin dependencias externas nuevas, generando `.shp/.shx/.dbf/.prj/.cpg`, separando automáticamente geometrías por tipo (`polygons`, `lines`, `points`), respetando columnas DBF ≤ 10 caracteres, CRS `EPSG:4326` y UTF-8 con acentos; validada en ida y vuelta con `shpjs`.
  - **Retorno controlado al flujo GIS:** `GIS/scripts/review.py import-geojson` ahora normaliza etiquetas humanas del GeoJSON editado en la web (`SEDE`, `TIPO`, `SUPERFICIE`, `DEPORTE`, `ESTADO`) hacia `review_manifest.json` sin auto-confirmar jamás sin evidencia y fecha.
- **Unificación canónica Web ↔ ArcGIS (`GIS/` + `Backend/` + `Frontend/`):**
  - **Fuente canónica única (`GIS/scripts/sync_canonical.py`):** comando único Docker (`docker compose run --rm gis python scripts/sync_canonical.py`) que genera `GIS/data/canonical/` (`canonical_dataset.json`, `canonical_facilities.geojson` [30], `canonical_origin_records.geojson` [41], `canonical_osm_only.geojson` [25], `canonical_boundaries.geojson` [3]) con áreas unificadas en `WGS84 Geod` (equivalente a PostGIS `ST_Area(geom::geography)`) y `AREA_UTM20` (`EPSG:32720`) de referencia, sin sobrescribir silenciosamente los nombres/deportes de `review_manifest.json`.
  - **Exportaciones ArcGIS desde los mismos registros:** regenera automáticamente `GIS/cartography/preliminar/` (`areas_preliminar.*` [28], `edificios_preliminar.*` [2], `limites_universitarios_ref.*` [3 con `OFICIAL=N`, `ESTADO=REF_OSM`], `areas_osm_only_preliminar.*` [25], `paquete_arcgis_preliminar_uagrm_g18.zip`, `paquete_arcgis_osm_only_preliminar_uagrm_g18.zip`), `GIS/cartography/tabla_campos_deportivos/campos_deportivos_combinados.*` + `_arcgis.zip` y sincroniza `Frontend/public/data/campos_deportivos_combinados.geojson`. Todos los Shapefiles tienen 5/5 componentes (`.shp/.shx/.dbf/.prj/.cpg`), `EPSG:4326`, UTF-8, DBF ≤ 8 chars y geometrías válidas verificadas con GeoPandas.
  - **Consumo unificado y descarga ArcGIS en la Web:** `local_geojson.py` lee directamente `GIS/data/canonical/`; `SportsTable.tsx` y `MapLayers.tsx` muestran el mismo `codigo` canónico que ArcGIS (`CODIGO`) con `osm_id` secundario cuando difiere; `arcgis_package.py` + `GET /api/cartografia/paquete-arcgis/{info,.zip}` alimentan el botón **"Descargar paquete ArcGIS (.zip)"** en la barra superior reutilizando el exportador Python/GeoPandas (con etiqueta `Preliminar` vs `Definitivo` y bloqueo estricto en producción mientras no exista exportación confirmada).
  - **Retorno controlado desde ArcGIS (`review.py import-arcgis`):** acepta `.shp`, `.zip` o `.geojson` editados en ArcMap/ArcGIS Pro, opera en dry-run por defecto, rechaza capas sin `.prj`/CRS, reproyecta automáticamente (ej. `EPSG:32720` → `EPSG:4326`), valida topología Shapely, nunca auto-confirma sin `EVIDENCIA` + `VERIFICADO` y nunca toca `GIS/data/raw/**` ni Supabase.
  - **Paridad verificada en vivo (`Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`):** `verify_consistency.py --api-url http://backend:8000/api/mapa/geojson?fuente=conciliado` validó **30/30 códigos de instalación y 3/3 límites universitarios con 0 discrepancias** entre FastAPI y GeoPandas. Guía paso a paso disponible en `Docs/GUIA_ARCGIS_ARCMAP_PRO.md`.
  - **Exportador oficial (`GIS/scripts/export_data.py`):** conserva bloqueo estricto (`ValueError`) mientras haya 0 confirmados y soporta `--boundaries`, `--boundaries-official` y `--with-zip` (`paquete_arcgis_definitivo_uagrm_g18.zip`).

- **Modelo SQL, seguridad Supabase e importador (`Database/` + `Backend/` + `GIS/`):**
  - **Esquema propio (`001_sig_deportivo_schema.sql`, `002_seed_catalogos.sql`):** modelo mixto (`MultiPolygon` / `Point` / `LineString`, `EPSG:4326`), índices GiST, restricciones de evidencia y catálogos completos.
  - **Seguridad Supabase (`Database/migrations/003_supabase_security_rls.sql` + `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`):** RLS habilitado en las 14 tablas, `security_invoker = true` en `v_leyenda`, `v_mapa` y `v_control_calidad`, revocación de escrituras a `PUBLIC`/`anon`/`authenticated`, `search_path` endurecido en trigger y plantilla de roles `sig_g18_readonly` / `sig_g18_importer`.
  - **Diagnóstico vivo Supabase (solo lectura):** conexión TLS activa (`PostgreSQL 17.12`), **PostGIS habilitado (`postgis: true`)**, `public` con **0 tablas** (`schema: "pending"`). **No se ejecutaron migraciones ni escrituras remotas.**
  - **Repositorios PostGIS e importador:** `transform.py` e `import_data.py` corregidos para no filtrar `survey/...` a `osm_id` y conservar `capacidad`/`alias`/`piso`; repositorios Backend en modo PostGIS ahora incluyen procedencia/evidencia/`osm_id` y `bbox` de sedes cuando exista geometría.

- **Integración visual Liquid Glass (`sebas` `0857277`) + funcionalidad (`Antony` `435cc14`) en `integracion-frontend-sebas`:**
  - **Interfaz mapa a pantalla completa (`100dvh`) Liquid Glass oscura:** dock flotante colapsable, búsqueda Spotlight (`/` / `Ctrl+K`), chips de filtros, controles flotantes (`MapControls`), ficha flotante (`SportsDetails`), leyenda compacta (`MapLegend`) y panel desplegable inferior (`AttributesSheet`) con pestañas *Instalaciones* y *Datos locales*.
  - **Selector de mapa base (`MapControls` + `mapConfig.ts`):** **OpenStreetMap predeterminado** (sin etiquetas Esri superpuestas) + alternativa **Esri Dark Gray** (con capa de referencia Esri), atribución sincronizada en leyenda/pie y contraste del cristal adaptado sobre OSM (`.basemap-osm`).
  - **Estabilidad cartográfica:** clave de halos por contenido (`buildHaloSignature`) para evitar geometrías obsoletas cuando cambia el filtro con igual conteo; geolocalización sin saltos forzados a otra sede; estado único de sede + límites estrictos (`filterBoundariesBySede`) + `computeViewportForState` + doble exportación visible (*Descargar paquete ArcGIS (.zip)* y *Descargar Shapefile (.zip)* en *Datos locales*).

- **Pruebas automatizadas ejecutadas (2026-12-05 — 45/45 en verde):**
  - **GIS (`pytest -v`):** **19/19 aprobadas** (incluyendo `sync_canonical`, verificación GeoPandas/consistencia, exportación definitiva con límites y ZIP, e `import-arcgis` con reproyección UTM 20S → WGS84).
  - **Backend (`pytest -v`):** **10/10 aprobadas** (incluyendo lectura canónica directa, `/api/cartografia/paquete-arcgis/{info,.zip}` preliminar/definitivo y bloqueo en producción).
  - **Frontend (`tsc --noEmit && vite build` + `vitest run`):** **16/16 aprobadas** (incluyendo regresión de selector de mapa base OSM/Esri sin fuga de etiquetas Esri y firma de halos sin geometrías obsoletas).

## 2. Conteos reales verificados (sin mezclar conceptos)

| Concepto | Cantidad | Detalle / Fuente |
|---|---:|---|
| Registros OSM raw principal (inmutable) | 515 | `SHA-256 c1524f39...` (`507 Polygon`, `7 Point`, `1 LineString`, 0 inválidos) |
| Registros OSM extracción El Vallecito (inmutable) | 19 | `SHA-256 892930c3...` (`19 Polygon`, 0 duplicados) |
| Total OSM deduplicado evaluado | 534 | `spatial_selection_report.json` |
| Límites universitarios candidatos (OSM no oficiales) | 3 | `CAMPUS`, `CU`, `VALLECITO` |
| Candidatos espaciales OSM (≤ 150 m) | 26 | 13 `contenido` + 13 `cercano` (18 CU, 3 Campus, 5 El Vallecito) |
| Instalaciones digitalizadas manualmente (Google Earth Pro) | 15 | 13 `area` + 2 `edificio` (12 CU, 3 Campus; todas `pendiente`) |
| Registros brutos combinados (OSM + digitalización) | 41 | 26 OSM + 15 digitalizadas (11 OSM solapan 10 polígonos digitalizados) |
| **Instalaciones únicas conciliadas (inventario de trabajo)** | **30** | **15 digitalizadas + 15 OSM adicionales** (28 `area` + 2 `edificio`; 21 CU, 4 Campus, 5 Vallecito) |
| Variante exclusivamente OSM (polígonos únicos) | 25 | Consolida `way/250692718` + `node/4062511758` sin trazados Google Earth |
| **Instalaciones confirmadas con evidencia** | **0** | `review_manifest.json` |
| **Instalaciones descartadas** | **0** | `review_manifest.json` |
| **Instalaciones pendientes de verificación** | **30 únicas (41 origen)** | Incluyen 6 piscinas y 4 canchas aledañas a revisar + conflicto `CAMPUS-POLI01` |
| Accesos (`punto_interes`) y senderos (`via`) deportivos | 0 | Ausentes en OSM deportivo actual; requieren levantamiento real |

## 3. Bloqueadores pendientes (requieren autorización o trabajo externo)

1. **Instalación autorizada en Supabase:** ejecutar `001`, `002` y `003` en Supabase y verificar `schema: "ready"`.
2. **Evidencia de campo y decisión de fuente/licencia:** documentar evidencia verificable para confirmar/descartar las 30 instalaciones únicas (en especial `CAMPUS-POLI01` vs *Cancha Municipal*, piscinas residenciales y canchas aledañas) y confirmar si la entrega final usará solo OSM o conjunto combinado autorizado respecto a términos de Google Earth Pro.
3. **Levantamiento real de accesos (`Point`) y senderos (`LineString`):** digitalizar o capturar en campo/QGIS/ArcMap los accesos y recorridos hacia instalaciones deportivas.
4. **Importación remota `--execute` y entrega cartográfica definitiva:** tras confirmar instalaciones con evidencia, ejecutar `import_data.py --execute` con autorización, correr `export_data.py --layer all --format all` hacia `GIS/cartography/exports/` y componer el plano final en ArcMap/QGIS siguiendo `GIS/cartography/GUIA_PLANO_FINAL.md`.
5. **Validación visual interactiva en navegador real:** comprobar en `http://localhost:5173` los filtros de sede, límites, zoom, tabla e importación/exportación (ver lista de pruebas visuales en el informe de cierre).

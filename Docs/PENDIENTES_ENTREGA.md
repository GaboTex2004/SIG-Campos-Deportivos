# Pendientes para la entrega final — SIG Deportivo UAGRM (Grupo 18)

Estado actualizado al `2026-12-05` tras la fase de consolidación e integración.

> **Lista canónica y detallada:** `Docs/ESPECIFICACIONES.md`. Procedimiento paso a paso de Supabase: `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`.

## 1. Bloqueadores externos, de campo y de autorización (P0)

| # | Pendiente | Responsable / Dependencia | Criterio de cierre |
|---|---|---|---|
| 1 | **Instalar esquema propio + seguridad RLS en Supabase** | Autorización expresa del responsable | Ejecutar en Supabase `001_sig_deportivo_schema.sql`, `002_seed_catalogos.sql` y `003_supabase_security_rls.sql` siguiendo `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`. Configurar rol de solo lectura para Backend y confirmar `GET /api/health/db` → `schema: "ready"`, `missing_tables: []`. |
| 2 | **Decisión de fuente (OSM vs. combinado) y evidencia UAGRM** | Equipo Grupo 18 + docente | Confirmar con el docente si los datos definitivos deben ser 100% OSM (ODbL) o si se autoriza el conjunto combinado (revisando términos de redistribución de Google Earth Pro). Reunir foto/acta/documento para cada instalación; resolver conflicto `CAMPUS-POLI01` vs OSM `way/310141580` (*Cancha Municipal*, `operator=gobierno`) y revisar/descartar las 6 piscinas y 4 canchas aledañas si son privadas. Registrar decisiones con `scripts/review.py`. |
| 3 | **Levantamiento real de accesos (`Point`) y senderos (`LineString`)** | Equipo Grupo 18 (QGIS / ArcMap / campo) | Verificado que el OSM deportivo actual tiene **0 entradas y 0 senderos** asociados a UAGRM. Levantar accesos principales (`punto_interes`, `Point`) y senderos peatonales (`via`, `LineString`) reales sin inventar coordenadas ni buffers, e incorporarlos con `scripts/review.py import-geojson`. |

## 2. Cierre operativo y entrega cartográfica (P0 — tras desbloquear P0 anteriores)

| # | Pendiente | Estimación | Criterio de cierre |
|---|---|---|---|
| 4 | **Carga transaccional autorizada en Supabase (`--execute`)** | 30 min | Correr `classify.py` → `transform.py` → `import_data.py` (dry-run con `eligible=true`, `error_count=0`) y, con autorización expresa y rol `sig_g18_importer`, ejecutar `SIG_ALLOW_DB_WRITE=1 ... import_data.py --execute`. Verificar idempotencia y `carga`. |
| 5 | **Validación visual interactiva en navegador (`geojson` y `postgis`)** | 30–45 min | Comprobar visualmente en `http://localhost:5173` los filtros por sede (`CU`, `CAMPUS`, `VALLECITO`, `Ver todas`), aislamiento de límites, combinaciones sin resultados, tabla, ficha, carga de `.shp`/`.zip` y descarga de Shapefile `.zip`, primero en `DATA_SOURCE=geojson` y luego en `DATA_SOURCE=postgis` con datos confirmados. |
| 6 | **Exportación oficial definitiva y plano final en ArcMap / QGIS** | 2–3 h | Ejecutar `export_data.py --layer all --format all` sobre datos confirmados hacia `GIS/cartography/exports/` (`areas.shp`, `edificios.shp`, `puntos_interes.shp`, `vias.shp` + CSV + GeoJSON + `export_provenance.json`). Mientras tanto, usar `GIS/cartography/preliminar/` **solo como borrador de trabajo**. Elaborar el plano en ArcMap/QGIS con los 10 elementos obligatorios de `GIS/cartography/GUIA_PLANO_FINAL.md`. |
| 7 | **Ensayo de exposición y respaldo** | 1 h | Ensayar demostración en vivo (web, filtros, edición/exportación SIG, consulta PostGIS y plano) y guardar respaldo del plano PDF, Shapefiles y repositorio. |

## 3. Ya resuelto y verificado en esta fase (no repetir)

- Sincronización de botones superiores y filtro lateral de sede; aislamiento estricto de límites por sede y centrado sin vista excesiva de Santa Cruz.
- Identificación exacta de procedencia (`osm` vs `digitalizacion_manual`), corrección de `codigo`, `sede`, `categoria`, `area_m2_preliminar` y eliminación de enlaces `openstreetmap.org/survey/...`.
- Conciliación de inventario de trabajo sin duplicados (`30` únicas + variante `25` solo OSM; *Estadio Universitario* consolidado en un único código con sus 3 IDs).
- Exportación Shapefile `.zip` desde la aplicación web (sin dependencias nuevas, separa por tipo geométrico, DBF ≤ 10 chars, UTF-8, `EPSG:4326`), paquetes preliminares separados por capa en `GIS/cartography/preliminar/` y retorno controlado vía `review.py import-geojson`.
- Unificación canónica Web ↔ ArcGIS (`GIS/scripts/sync_canonical.py`, `GIS/data/canonical/`), paridad **30/30 códigos y 3/3 límites con 0 discrepancias** verificada en vivo (`Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`), botón web **"Descargar paquete ArcGIS (.zip)"** respaldado por el exportador Python/GeoPandas (`/api/cartografia/paquete-arcgis.zip`), importación controlada de ediciones ArcGIS (`review.py import-arcgis`) y guía paso a paso `Docs/GUIA_ARCGIS_ARCMAP_PRO.md`.
- Migración de seguridad Supabase `003_supabase_security_rls.sql` y corrección de `GUIA_PLANO_FINAL.md` (modelo mixto).
- Integración del diseño oscuro Liquid Glass de `sebas` (`0857277`) sobre la base funcional de `Antony` (`435cc14`) en la rama `integracion-frontend-sebas`, con selector de mapa base (**OpenStreetMap predeterminado** + **Esri Dark Gray**), halos por clave de contenido, ambas exportaciones visibles (*Descargar paquete ArcGIS (.zip)* y *Descargar Shapefile (.zip)*) y **45/45 pruebas automatizadas en verde** (19 GIS, 10 Backend, 16 Frontend).

# Pendientes para la entrega final — SIG Deportivo UAGRM (Grupo 18)

Estado actualizado al `2026-12-05` tras el cierre operativo y académico en la rama `Antony` (base `c4bc1c6`).

> **Lista canónica y detallada:** `Docs/ESPECIFICACIONES.md` · **Guía de entrega:** `Docs/GUIA_ENTREGA_FINAL.md` · **Guía de defensa:** `Docs/GUIA_DEMOSTRACION.md` · **Supabase:** `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`.

## 1. Bloqueadores externos, de campo y de autorización (P0)

| # | Pendiente | Responsable / Dependencia | Criterio de cierre |
|---|---|---|---|
| 1 | **Verificación de campo, evidencia UAGRM y decisión de fuente/licencia** | Equipo Grupo 18 + docente | Completar `GIS/data/review/plantilla_revision_equipo.csv` (apoyándose en `Docs/MATRIZ_REVISION_GEOGRAFICA.md` y `GIS/data/review/revision_instalaciones_equipo.html`). Reunir foto/acta para las `16` instalaciones prioritarias, resolver `CAMPUS-POLI01` vs OSM `way/310141580` (*Cancha Municipal*, `operator=gobierno`), descartar piscinas/canchas privadas externas y confirmar con el docente si se entrega la variante 100% OSM (ODbL) o combinada respecto a términos de Google Earth Pro. Importar con `review.py import-csv --dry-run` y luego sin `--dry-run`. |
| 2 | **Selección y verificación de accesos (`Point`) y senderos (`LineString`)** | Equipo Grupo 18 (ArcMap 10.8 / QGIS / campo) | Revisar las capas candidatas ya extraídas en `GIS/data/review/access_paths/` (`32` puntos de acceso y `399` tramos de senderos/vías OSM) siguiendo `GUIA_ACCESOS_Y_SENDEROS.md`, seleccionar y confirmar con evidencia únicamente los accesos y senderos reales hacia instalaciones deportivas (o digitalizar los faltantes) e importarlos con `review.py import-arcgis`. |
| 3 | **Instalar esquema propio + seguridad RLS en Supabase** | Autorización expresa del responsable | Ejecutar en Supabase SQL Editor `001_sig_deportivo_schema.sql`, `002_seed_catalogos.sql` y `003_supabase_security_rls.sql` siguiendo `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`. Asignar contraseñas a `sig_g18_readonly` y `sig_g18_importer` (ambos sin `BYPASSRLS`), configurar el Backend con `sig_g18_readonly` y confirmar `GET /api/health/db` → `schema: "ready"`, `missing_tables: []`. |

## 2. Cierre operativo y entrega cartográfica (P0 — tras desbloquear P0 anteriores)

| # | Pendiente | Estimación | Criterio de cierre |
|---|---|---|---|
| 4 | **Carga transaccional autorizada en Supabase (`--execute`)** | 20–30 min | Correr `classify.py` → `transform.py` → `import_data.py` (dry-run `eligible=true`, `error_count=0`) y, con autorización expresa y rol `sig_g18_importer`, ejecutar `SIG_ALLOW_DB_WRITE=1 ... import_data.py --execute`. Verificar idempotencia y auditoría en `carga`. |
| 5 | **Exportación oficial definitiva y maquetación del plano final en ArcMap 10.8** | 1.5–2.5 h | Ejecutar `sync_canonical.py --dataset confirmado` para generar `GIS/cartography/exports/paquete_arcgis_definitivo_uagrm_g18.zip` (con `manifest_sha256` y `confirmed_fingerprint_sha256` vigentes). Maquetar en **ArcMap 10.8** (Layout View, Data Frame `EPSG:32720`) y exportar el plano PDF definitivo (`300 dpi`) con los 10 elementos obligatorios de `Docs/GUIA_ARCGIS_ARCMAP_PRO.md` y `GIS/cartography/GUIA_PLANO_FINAL.md`. |
| 6 | **Validación visual interactiva en navegador real (`geojson` y `postgis`)** | 20–30 min | Abrir `http://localhost:5173` en Chrome/Edge y verificar visualmente OpenStreetMap vs Esri Dark Gray, atribuciones, filtros `CU`/`CAMPUS`/`VALLECITO`/`Ver todas`, búsqueda, ficha, tabla, importación Shapefile, edición temporal, descargas CSV/GeoJSON/Shapefile ZIP/Paquete ArcGIS, responsive y navegación por teclado (primero en `geojson` y luego en `postgis` confirmado). |
| 7 | **Ensayo de defensa y respaldo final** | 45–60 min | Ensayar los 13 pasos de `Docs/GUIA_DEMOSTRACION.md`, revisar la lista de entregables de `Docs/GUIA_ENTREGA_FINAL.md` y confirmar `git commit`/`git push` únicamente cuando el equipo lo autorice. |

## 3. Ya resuelto y verificado (no repetir)

- Integración completa de `sebas` (`0857277`) y `Antony` (`435cc14`) ya publicada en `Antony` (`c4bc1c6`): diseño Liquid Glass oscuro, selector **OpenStreetMap predeterminado** + **Esri Dark Gray**, estado único de sede, límites estrictos por sede, halos por contenido y doble descarga visible (*Descargar paquete ArcGIS (.zip)* y *Descargar Shapefile (.zip)*).
- Matriz geográfica de las 30 instalaciones con fuentes públicas verificadas y análisis legal Google Earth Pro vs. OSM ODbL (`Docs/MATRIZ_REVISION_GEOGRAFICA.md`) + kit editable CSV/HTML (`plantilla_revision_equipo.csv`, `revision_instalaciones_equipo.html`, `review.py import-csv --dry-run` en español).
- Extracción Overpass dedicada y acotada a las 3 sedes (`GIS/scripts/extract_access_paths.py`): raw inmutable (`450` elementos) + `32` accesos (`Point`) y `399` senderos/vías (`LineString`) candidatos en `GIS/data/review/access_paths/` (GeoJSON, CSV, Shapefile y guía).
- SQL `003_supabase_security_rls.sql` endurecido con roles `sig_g18_readonly` y `sig_g18_importer` **sin `BYPASSRLS`**, poda de obsoletos acotada a `grupo_id = 18` en `import_data.py` y **prueba E2E completa en PostGIS 17 local aislado** incluyendo FastAPI `DATA_SOURCE=postgis` real y exportación Shapefile confirmada.
- Protección anti-obsolescencia de ZIPs definitivos (`export_data.py` + `arcgis_package.py` validan `manifest_sha256`, `confirmed_total > 0`, `confirmed_fingerprint_sha256` y variante).
- Paridad en vivo Web ↔ ArcGIS (`30/30` códigos, `3/3` límites, `0` discrepancias) y validación directa de los **7 Shapefiles con ArcGIS Desktop 10.8 (`ArcPy CheckGeometry`: `0` errores geométricos, `EPSG:4326`, UTF-8)**.
- Guías finales `Docs/GUIA_ENTREGA_FINAL.md` y `Docs/GUIA_DEMOSTRACION.md`.
- **48/48 pruebas automatizadas en verde** (`21` GIS, `11` Backend, `16` Frontend + `tsc --noEmit && vite build`) y contenedores Docker saludables.

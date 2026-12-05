# MEMORIA.md — Memoria temporal de trabajo

> **Leer al inicio de cada sesión. Actualizar al cierre.**
> Esta memoria es temporal: agregar lo esencial, eliminar lo resuelto y mantenerla corta (idealmente ≤ 80 líneas).
> No guardar secretos, `DATABASE_URL`, tokens, logs ni volcados de datos. El detalle de tareas va en `Docs/ESPECIFICACIONES.md`.
> Última actualización: **2026-12-05**.

## Identidad

- **Proyecto:** SIG Deportivo UAGRM — Grupo 18 · INF442-SA. Aplicación académica pública de **solo lectura**.
- **Repositorio:** https://github.com/GaboTex2004/SIG-Campos-Deportivos
- **Rama actual local:** `Antony` (incorporó todos los commits de `origin/sebas` hasta `f96b30b` + consolidación final local sin commit). `main` = base estable.
- **Stack:** React 18 + TypeScript + Vite + Tailwind + Leaflet | FastAPI + SQLAlchemy + psycopg | GIS CLI con GeoPandas/Shapely/PyProj | Supabase PostgreSQL/PostGIS | Docker Compose.

## Estado vivo (verificado 2026-12-05)

- **Modelo mixto:** `area`/`edificio`/`sede` → `MultiPolygon`; `punto_interes` → `Point`; `via` → `LineString` (EPSG:4326). Verificado en SQL, Backend, Frontend, importador, exportador y `GUIA_PLANO_FINAL.md` (corregida).
- **Mapa, sedes y límites (corregido):** botones superiores de sede y filtro lateral comparten un único estado `sede`; los límites OSM se filtran estrictamente a la sede activa (`CU` muestra solo `CU`, nunca Campus/Vallecito); combinaciones sin resultados muestran mensaje claro sin borrar filtros y encuadran únicamente el límite de la sede seleccionada.
- **Fuentes y conciliación (corregido):** `local_geojson.py` ya separa `osm` vs `digitalizacion_manual` (sin URLs `openstreetmap.org/survey/...`, sin perder `codigo`, `sede`, `categoria` ni `area_m2_preliminar`). Vista por fuente seleccionable en UI y API (`conciliado` = 30 únicas, `osm` = 26, `digitalizacion_manual` = 15, `todos` = 41). Estadio Universitario consolidado en un único código (`CU-ESTADIO01`) con sus 3 IDs (`survey/CU-ESTADIO01`, `way/250692718`, `node/4062511758`), sin sumar áreas.
- **Datos actuales:** 534 OSM deduplicados (515 raw + 19 El Vallecito) → 26 candidatos espaciales OSM; 15 digitalizaciones Google Earth Pro (`pendiente`); **30 instalaciones únicas conciliadas** (28 `area` + 2 `edificio`; 21 CU, 4 Campus, 5 Vallecito; variante 100% OSM: 25 polígonos). **0 confirmadas, 0 descartadas**. 0 entradas/senderos en OSM deportivo actual.
- **Unificación Web ↔ ArcGIS (verificado 2026-12-05):** `GIS/scripts/sync_canonical.py` (comando único `docker compose run --rm gis python scripts/sync_canonical.py`) genera la fuente canónica única en `GIS/data/canonical/` (superficies `WGS84 Geod` unificadas + `AREA_UTM20`, códigos canónicos idénticos) y exporta desde esos mismos registros los Shapefiles `.shp/.shx/.dbf/.prj/.cpg`, CSV, GeoJSON y ZIPs por capa (`areas_preliminar`, `edificios_preliminar`, `limites_universitarios_ref` con `OFICIAL=N`, `areas_osm_only_preliminar`, `campos_deportivos_combinados`). El Backend (`local_geojson.py` + `arcgis_package.py`) lee la fuente canónica y sirve `GET /api/cartografia/paquete-arcgis.zip` (botón **"Descargar paquete ArcGIS (.zip)"** en la web con etiqueta `Preliminar` vs `Definitivo`, bloqueado en `production` sin confirmados). `review.py import-arcgis` permite reimportar correcciones desde ArcGIS (`.shp/.zip/.geojson`, reproyección automática a `EPSG:4326`, dry-run por defecto, sin auto-confirmar).
- **Verificación de consistencia en vivo:** `verify_consistency.py --api-url http://backend:8000/api/mapa/geojson?fuente=conciliado` confirmó **30/30 códigos y 3/3 límites con 0 discrepancias** entre FastAPI y GeoPandas (`Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`). Guía completa ArcMap 10.8 / ArcGIS Pro en `Docs/GUIA_ARCGIS_ARCMAP_PRO.md`.
- **SQL y Supabase:** `001` (esquema mixto) + `002` (catálogos) + nuevo **`003_supabase_security_rls.sql`** (RLS en 14 tablas, `security_invoker=true` en 3 vistas, bloqueo de escrituras a `PUBLIC`/`anon`/`authenticated`, plantilla de roles `sig_g18_readonly`/`sig_g18_importer`) + guía `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`. Supabase vivo (solo lectura): TLS OK, `postgis: true`, `public` con 0 tablas (`schema: "pending"`). No se ejecutó DDL ni escritura remota.
- **Importador `--execute`:** `transform.py` e `import_data.py` corregidos para no guardar `survey/...` en `osm_id` y preservar `capacidad`/`alias`/`piso`. Dry-run OK (0 filas confirmadas).
- **Pruebas y Docker (verificados 2026-12-05):** `docker compose config --quiet` OK; `frontend` (`:5173`) y `backend` (`:8000`) saludables en `postgis` (`503 SCHEMA_PENDING`) y `geojson` (`200 OK`); **GIS 19 passed**, **Backend 10 passed**, **Frontend 14 passed** (**43/43**).

## Bloqueadores actuales (externos / requieren decisión o autorización)

1. **Autorización Supabase:** ejecutar `001`, `002`, `003` en Supabase y confirmar `/api/health/db` → `schema: "ready"`.
2. **Evidencia y licencia:** reunir evidencia verificable (foto/acta/documento) para confirmar instalaciones y resolver `CAMPUS-POLI01` vs OSM `way/310141580` (*Cancha Municipal*). Definir si el conjunto definitivo será 100% OSM (ODbL) o combinado tras revisar términos de Google Earth Pro.
3. **Accesos y senderos:** levantar `Point` (`punto_interes`) y `LineString` (`via`) reales en QGIS/ArcMap o campo.
4. **Entrega final:** ejecutar `import_data.py --execute` (con autorización), `export_data.py --layer all --format all` sobre confirmados, elaborar el plano final en ArcMap/QGIS y realizar prueba visual en navegador.

## Reglas que no se rompen

- Raw inmutables: SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6` (principal) y `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a` (El Vallecito).
- Cercanía espacial ≠ pertenencia UAGRM. Solo `confirmado` con evidencia + fecha + revisor.
- Nunca inventar geometrías, entradas, senderos, superficies ni capacidades; fail-closed en PostGIS; solo lectura pública; nunca exponer secretos ni hacer commit/push/DDL remoto sin autorización.

## Dónde mirar

- Procedimiento Supabase: `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md` y `Database/migrations/001..003*.sql`.
- Inventario conciliado y preliminares: `GIS/data/review/inventario_trabajo_conciliado.{csv,geojson,json}` y `GIS/cartography/preliminar/`.
- Estado y pendientes: `Docs/ESTADO_IMPLEMENTACION.md`, `Docs/PENDIENTES_ENTREGA.md` y `Docs/ESPECIFICACIONES.md`.

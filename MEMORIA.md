# MEMORIA.md — Memoria temporal de trabajo

> **Leer al inicio de cada sesión. Actualizar al cierre.**
> Esta memoria es temporal: agregar lo esencial, eliminar lo resuelto y mantenerla corta (idealmente ≤ 80 líneas).
> No guardar secretos, `DATABASE_URL`, tokens, logs ni volcados de datos. El detalle de tareas va en `Docs/ESPECIFICACIONES.md`.
> Última actualización: **2026-12-05**.

## Identidad

- **Proyecto:** SIG Deportivo UAGRM — Grupo 18 · INF442-SA. Aplicación académica pública de **solo lectura**.
- **Repositorio:** https://github.com/GaboTex2004/SIG-Campos-Deportivos
- **Rama actual:** `integracion-frontend-sebas` (merge en preparación de `origin/sebas` `0857277` sobre `Antony` `435cc14`, ancestro común `f96b30b`; sin commit ni push automático). `main` = base estable.
- **Stack:** React 18 + TypeScript + Vite + Tailwind + Leaflet | FastAPI + SQLAlchemy + psycopg | GIS CLI con GeoPandas/Shapely/PyProj | Supabase PostgreSQL/PostGIS | Docker Compose.

## Estado vivo (verificado 2026-12-05)

- **Modelo mixto:** `area`/`edificio`/`sede` → `MultiPolygon`; `punto_interes` → `Point`; `via` → `LineString` (EPSG:4326). Verificado en SQL, Backend, Frontend, importador, exportador y `GUIA_PLANO_FINAL.md`.
- **Integración visual + funcional (`Antony` + `sebas`):**
  - **Diseño Liquid Glass oscuro de `sebas`:** mapa a pantalla completa (`100dvh`), dock flotante colapsable, búsqueda Spotlight (`/` / `Ctrl+K`), chips de filtros, controles flotantes (`MapControls`), ficha flotante (`SportsDetails`), leyenda compacta (`MapLegend`) y panel inferior desplegable (`AttributesSheet`) con pestañas *Instalaciones* y *Datos locales*.
  - **Selector de mapa base:** **OpenStreetMap predeterminado** (sin etiquetas Esri superpuestas) + alternativa **Esri Dark Gray** (con referencia Esri) intercambiable desde `MapControls` y atribución sincronizada en `MapLegend`/`AttributesSheet`. Contraste del glass adaptado automáticamente sobre OSM (`.basemap-osm`).
  - **Lógica funcional de `Antony` 100% preservada:** estado único de sede (`CAMPUS`, `CU`, `VALLECITO`, `Ver todas`), aislamiento estricto de límites (`filterBoundariesBySede`), encuadre único sin saltos (`computeViewportForState`), sin reseteo automático de filtros incompatibles, halos con clave por contenido (sin geometrías obsoletas), geolocalización sin forzar saltos de sede, diferenciación visual/textual `osm` vs `digitalizacion_manual` (sin URLs `openstreetmap.org/survey/...`), filtro por fuente (`conciliado` = 30, `osm` = 26, `digitalizacion_manual` = 15, `todos` = 41) y contadores transparentes.
- **Datos actuales:** 534 OSM deduplicados (515 raw + 19 El Vallecito) → 26 candidatos espaciales OSM; 15 digitalizaciones Google Earth Pro (`pendiente`); **30 instalaciones únicas conciliadas** (28 `area` + 2 `edificio`; 21 CU, 4 Campus, 5 Vallecito; variante 100% OSM: 25 polígonos); **3 límites universitarios referenciales OSM** (`OFICIAL=N`). **0 confirmadas, 0 descartadas**. 0 entradas/senderos en OSM deportivo actual.
- **Unificación Web ↔ ArcGIS y exportaciones:** `GIS/scripts/sync_canonical.py` (`docker compose run --rm gis python scripts/sync_canonical.py`) mantiene la fuente canónica única (`GIS/data/canonical/`) y genera Shapefiles `.shp/.shx/.dbf/.prj/.cpg`, CSV, GeoJSON y ZIPs por capa (`GIS/cartography/preliminar/`, `tabla_campos_deportivos/`). Web mantiene visibles **dos descargas diferenciadas**: **"Descargar paquete ArcGIS (.zip)"** (servido por FastAPI desde Python/GeoPandas con etiqueta `Preliminar`/`Definitivo`, bloqueado en producción sin confirmados) y **"Descargar Shapefile (.zip)"** + CSV/GeoJSON en *Datos locales* (capa temporal en navegador, independiente de filtros). `review.py import-arcgis` reimporta ediciones desde ArcGIS sin auto-confirmar. Consistencia en vivo `verify_consistency.py`: **30/30 códigos y 3/3 límites, 0 discrepancias** (`Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`).
- **SQL y Supabase:** `001` (esquema mixto) + `002` (catálogos) + `003_supabase_security_rls.sql` (RLS en 14 tablas, `security_invoker=true` en 3 vistas, roles `sig_g18_readonly`/`sig_g18_importer`) + `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`. Supabase vivo (solo lectura): TLS OK, `postgis: true`, `public` con 0 tablas (`schema: "pending"`). Sin DDL ni escritura remota.
- **Pruebas y Docker (verificados 2026-12-05):** `docker compose config --quiet` OK; `frontend` (`:5173`) y `backend` (`:8000`) `Up (healthy)` en modo `development` + `geojson` (`/api/health` → `200 OK`, `/api/health/db` → `postgis: true, schema: "pending"`, `/api/cartografia/paquete-arcgis.zip` → `200 OK`); **GIS 19 passed**, **Backend 10 passed**, **Frontend 16 passed** + `tsc --noEmit && vite build` OK (**45/45**).

## Bloqueadores actuales (externos / requieren decisión o autorización)

1. **Autorización Supabase:** ejecutar `001`, `002`, `003` en Supabase y confirmar `/api/health/db` → `schema: "ready"`.
2. **Evidencia y licencia:** reunir evidencia verificable (foto/acta/documento) para confirmar instalaciones y resolver `CAMPUS-POLI01` vs OSM `way/310141580` (*Cancha Municipal*). Definir si la entrega definitiva será 100% OSM (ODbL) o combinada respecto a términos de Google Earth Pro.
3. **Accesos y senderos:** levantar `Point` (`punto_interes`) y `LineString` (`via`) reales en QGIS/ArcMap o campo.
4. **Entrega final:** ejecutar `import_data.py --execute` (con autorización), `export_data.py --layer all --format all --with-zip` sobre confirmados, elaborar el plano final (`Docs/GUIA_ARCGIS_ARCMAP_PRO.md` / `GIS/cartography/GUIA_PLANO_FINAL.md`) y realizar validación visual en navegador.

## Reglas que no se rompen

- Raw inmutables: SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6` (principal) y `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a` (El Vallecito).
- Cercanía espacial ≠ pertenencia UAGRM. Solo `confirmado` con evidencia + fecha + revisor.
- Nunca inventar geometrías, entradas, senderos, superficies ni capacidades; fail-closed en PostGIS; solo lectura pública; nunca exponer secretos ni hacer commit/push/DDL remoto sin autorización.

## Dónde mirar

- Procedimiento Supabase: `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md` y `Database/migrations/001..003*.sql`.
- Interoperabilidad Web ↔ ArcGIS: `Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md` y `Docs/GUIA_ARCGIS_ARCMAP_PRO.md`.
- Estado y pendientes: `Docs/ESTADO_IMPLEMENTACION.md`, `Docs/PENDIENTES_ENTREGA.md` y `Docs/ESPECIFICACIONES.md`.

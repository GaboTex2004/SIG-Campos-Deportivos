# MEMORIA.md — Memoria temporal de trabajo

> **Leer al inicio de cada sesión. Actualizar al cierre.**
> Esta memoria es temporal: agregar lo esencial, eliminar lo resuelto y mantenerla corta (idealmente ≤ 80 líneas).
> No guardar secretos, `DATABASE_URL`, tokens, logs ni volcados de datos. El detalle de tareas va en `Docs/ESPECIFICACIONES.md`.
> Última actualización: **2026-12-05 (Cierre operativo y académico)**.

## Identidad

- **Proyecto:** SIG Deportivo UAGRM — Grupo 18 · INF442-SA. Aplicación académica pública de **solo lectura**.
- **Repositorio:** https://github.com/GaboTex2004/SIG-Campos-Deportivos
- **Rama actual:** `Antony` (base confirmada y publicada en `c4bc1c6`, con la integración de `origin/sebas` ya consolidada; 0 commits nuevos posteriores en `origin/sebas`). `main` = base estable.
- **Stack:** React 18 + TypeScript + Vite + Tailwind + Leaflet | FastAPI + SQLAlchemy + psycopg | GIS CLI con GeoPandas/Shapely/PyProj | Supabase PostgreSQL/PostGIS | Docker Compose.

## Estado vivo (verificado 2026-12-05)

- **Modelo mixto:** `area`/`edificio`/`sede` → `MultiPolygon`; `punto_interes` → `Point`; `via` → `LineString` (EPSG:4326). Verificado en SQL, Backend, Frontend, importador, exportador, ArcGIS 10.8 y `GUIA_PLANO_FINAL.md`.
- **Frontend integrado (`Antony` + `sebas`):** diseño Liquid Glass oscuro (`100dvh`), mapa base **OpenStreetMap predeterminado** + **Esri Dark Gray** intercambiable, estado único de sede (`CAMPUS`, `CU`, `VALLECITO`, `Ver todas`), límites estrictos por sede, halos por firma de contenido, filtro por fuente (`conciliado` 30, `osm` 26, `digitalizacion_manual` 15, `todos` 41) y doble exportación visible (*Descargar paquete ArcGIS (.zip)* y *Descargar Shapefile (.zip)* en *Datos locales*).
- **Inventario deportivo y matriz de verificación:** 534 OSM deportivos deduplicados (515 raw + 19 El Vallecito) → 26 candidatos espaciales; 15 digitalizaciones manuales (`pendiente`); **30 instalaciones únicas conciliadas** (28 `area` + 2 `edificio`; 21 CU, 4 Campus, 5 Vallecito; variante 100% OSM ODbL: 25 polígonos); **3 límites universitarios referenciales OSM** (`OFICIAL=N`). **0 confirmadas, 0 descartadas.** Matriz completa con fuentes públicas verificadas y licencias en `Docs/MATRIZ_REVISION_GEOGRAFICA.md`; kit editable para el equipo en `GIS/data/review/plantilla_revision_equipo.csv` (dry-run `review.py import-csv` OK, 0 errores) y `revision_instalaciones_equipo.html`.
- **Accesos y senderos OSM (extracción Overpass acotada):** `GIS/scripts/extract_access_paths.py` generó raw inmutable (`450` elementos en `GIS/data/raw/access_paths/accesos_senderos_osm_raw.geojson`) y capas de trabajo `pendiente` en `GIS/data/review/access_paths/`: **`32` puntos candidatos de acceso (`Point`)** y **`399` tramos de senderos/vías (`LineString`)** con `LONG_M` geodésica (`0` confirmados).
- **Web ↔ ArcGIS, anti-obsolescencia y ArcGIS 10.8:** `sync_canonical.py` mantiene `GIS/data/canonical/` y los Shapefiles/ZIP sincronizados; `verify_consistency.py --api-url http://backend:8000/api/mapa/geojson?fuente=conciliado` → **30/30 códigos y 3/3 límites, 0 discrepancias**. `export_data.py` + `arcgis_package.py` validan `manifest_sha256`, `confirmed_total > 0`, `confirmed_fingerprint_sha256` y variante (rechaza ZIPs definitivos obsoletos). **Local ArcGIS Desktop 10.8 (`ArcPy`)** validó los 7 Shapefiles con `0` errores geométricos (`CheckGeometry`, `EPSG:4326`, UTF-8).
- **SQL, RLS sin `BYPASSRLS`, importador y prueba PostGIS 17 E2E:** `003_supabase_security_rls.sql` define `sig_g18_readonly` y `sig_g18_importer` **sin `BYPASSRLS`**, con RLS estricto `grupo_id = 18`, `carga`/`schema_version`/`v_control_calidad` ocultos al público/readonly y poda de obsoletos (`prune_stale=True`) acotada a `grupo_id = 18` en `import_data.py`. Validado **E2E real en PostGIS 17 local aislado** (migraciones x2, RLS/permisos, upsert, idempotencia, rollback, update/prune, FastAPI `DATA_SOURCE=postgis` con `sig_g18_readonly` y exportación Shapefile confirmada). Supabase vivo (solo lectura): TLS OK, `postgis: true`, `schema: "pending"` (0 tablas; sin escritura remota).
- **Pruebas y Docker (verificados 2026-12-05):** `docker compose config --quiet` OK; `frontend` (`:5173`) y `backend` (`:8000`) `Up (healthy)` en `development` + `geojson`; **GIS 21 passed**, **Backend 11 passed**, **Frontend 16 passed** + `tsc --noEmit && vite build` OK (**48/48 en verde**).

## Bloqueadores actuales (requieren acción humana o autorización externa)

1. **Verificación de campo y licencia:** llenar evidencia/decisiones en `GIS/data/review/plantilla_revision_equipo.csv` (resolver `CAMPUS-POLI01` vs *Cancha Municipal*, descartar piscinas/canchas externas) y confirmar con el docente si se entrega 100% OSM (ODbL) o combinado respecto a Google Earth Pro.
2. **Selección de accesos y senderos:** confirmar los accesos (`Point`) y senderos (`LineString`) reales a partir de `GIS/data/review/access_paths/` (o digitalizar los faltantes).
3. **Instalación y carga autorizada en Supabase:** ejecutar `001`–`003` en Supabase (`Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`) y correr `import_data.py --execute` con autorización y datos confirmados.
4. **Entrega cartográfica y revisión visual:** ejecutar `sync_canonical.py --dataset confirmado`, maquetar y exportar el plano PDF definitivo en ArcMap 10.8 (`Docs/GUIA_ARCGIS_ARCMAP_PRO.md`, `GIS/cartography/GUIA_PLANO_FINAL.md`), validar visualmente en navegador real (`http://localhost:5173`) y ensayar defensa (`Docs/GUIA_DEMOSTRACION.md`).

## Reglas que no se rompen

- Raw inmutables SHA-256: `c1524f39...` (OSM principal), `892930c3...` (El Vallecito) y `738f0ce0...` (Overpass accesos/senderos).
- Cercanía espacial ≠ pertenencia UAGRM. Solo `confirmado` con evidencia + fecha + revisor.
- Nunca inventar geometrías/evidencias; fail-closed en PostGIS y exportación definitiva; solo lectura pública; nunca exponer secretos ni hacer commit/push/DDL remoto sin autorización.

## Dónde mirar

- Matriz geográfica y licencias: `Docs/MATRIZ_REVISION_GEOGRAFICA.md` · Kit equipo: `GIS/data/review/plantilla_revision_equipo.csv` y `revision_instalaciones_equipo.html`.
- Entrega y defensa: `Docs/GUIA_ENTREGA_FINAL.md`, `Docs/GUIA_DEMOSTRACION.md`, `Docs/GUIA_ARCGIS_ARCMAP_PRO.md`, `Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`.
- Supabase y estado: `Database/PROCEDIMIENTO_INSTALACION_SUPABASE.md`, `Docs/ESTADO_IMPLEMENTACION.md`, `Docs/PENDIENTES_ENTREGA.md`.

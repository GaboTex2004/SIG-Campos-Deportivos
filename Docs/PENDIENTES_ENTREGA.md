# Pendientes para la entrega final (Día 2) — SIG Deportivo UAGRM (Grupo 18)

Estado actualizado al `2026-12-03`.

> **Lista canónica y detallada:** `Docs/ESPECIFICACIONES.md`. Este documento resume el estado de cierre del Día 1; si hay diferencias, prevalece `Docs/ESPECIFICACIONES.md`.

## 1. Bloqueadores externos y de campo (P0)

| # | Pendiente | Responsable / Dependencia | Criterio de cierre |
|---|---|---|---|
| 1 | **Diseñar, versionar y dejar listo el esquema propio PostGIS del Grupo 18** | Equipo Grupo 18 + autorización expresa del usuario | SQL versionado en `Database/migrations/` (`001` esquema, `002` catálogos). Revisar/validar en PostGIS local y alinear Backend/importador. **No instalar en Supabase hasta autorización**; luego comprobar `GET /api/health/db` → `schema: "ready"`. No se depende del SQL del Grupo 2. |
| 2 | **Evidencia UAGRM de las 15 instalaciones digitalizadas (Campus/CU)** | Equipo Grupo 18 | Hay 15 instalaciones `pendiente` en `review_manifest.json` (13 `area` + 2 `edificio`), con geometría válida. Reunir acta, foto de campo o documento institucional; resolver la contradicción de `CAMPUS-POLI01` con OSM `way/310141580` (*Cancha Municipal*, `operator=gobierno`). Registrar `evidence`, `verified_at`, `reviewer` y atributos verificados con `scripts/review.py`. El Vallecito queda diferido. |
| 3 | **Accesos, senderos y atributos faltantes** | Equipo Grupo 18 (Google Earth / QGIS / ArcMap) | Los 15 perímetros de canchas/edificios ya están digitalizados; faltan accesos y senderos con **geometría real (`LineString`)** y atributos como `material`/`acceso` cuando se puedan sustentar. No convertir puntos/líneas con buffers. Importar con `scripts/review.py import-geojson`. |

## 2. Integración final y entrega cartográfica (P0 — tras desbloquear lo anterior)

| # | Pendiente | Estimación | Criterio de cierre |
|---|---|---|---|
| 4 | **Completar adaptador transaccional `--execute` en `GIS/scripts/import_data.py`** | 1.5–2 h | Validar nombres exactos de tablas/columnas del esquema propio, usar rol con permisos de escritura controlada, transacciones con rollback e idempotencia por `codigo`, con `grupo_id=18`. Ejecutar solo con autorización expresa. |
| 5 | **Validación integral en modo `DATA_SOURCE=postgis` y prueba interactiva en navegador** | 1–1.5 h | Cambiar a `DATA_SOURCE=postgis`, comprobar que `http://localhost:5173` carga capas reales desde Supabase (sin candidatos pendientes), verificar MultiPolygon/agujeros, búsqueda, filtros, ficha, tabla y vista móvil en navegador real. |
| 6 | **Exportación académica definitiva y plano final en ArcMap/QGIS** | 2–3 h | Ejecutar `export_data.py --layer all --format all` sobre datos confirmados, verificar `.shp/.shx/.dbf/.prj/.cpg` + CSV + GeoJSON + `export_provenance.json`, y elaborar el plano con los 9 elementos obligatorios (`GIS/cartography/GUIA_PLANO_FINAL.md`). |
| 7 | **Ensayo de exposición y respaldo** | 1 h | Ensayar demostración en vivo (web + consulta espacial + edición/exportación SIG) y guardar respaldo del plano y capas exportadas. |

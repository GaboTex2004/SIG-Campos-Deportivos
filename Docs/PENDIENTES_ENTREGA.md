# Pendientes para la entrega final (Día 2) — SIG Deportivo UAGRM (Grupo 18)

Estado al cierre del Día 1 (`2026-12-02`).

## 1. Bloqueadores externos y de campo (P0)

| # | Pendiente | Responsable / Dependencia | Criterio de cierre |
|---|---|---|---|
| 1 | **Recibir e instalar el SQL común oficial (Grupo 2 — Rectorado 2)** | Grupo 2 + autorización expresa del usuario | Versionar el SQL en `Database/migrations/`, ejecutarlo en Supabase (PostGIS ya está habilitado) y comprobar que `GET /api/health/db` devuelve `schema: "ready"`. |
| 2 | **Verificación de campo y evidencia UAGRM de los 26 candidatos** | Equipo Grupo 18 | Revisar los 13 candidatos `contenido` y 13 `cercano` (incluyendo verificar `way/310141580` *Cancha Municipal*, `node/4062511758` + `way/250692718`, las canchas contiguas `way/1210825968`/`1210825969`, y descartar piscinas privadas vecinas). Registrar decisiones con evidencia y fecha en `GIS/data/review/review_manifest.json` vía `scripts/review.py`. |
| 3 | **Digitalización de perímetros, coliseos, accesos y senderos faltantes** | Equipo Grupo 18 (QGIS / ArcMap) | Digitalizar en `EPSG:4326` los polígonos reales faltantes (y accesos/senderos del sector deportivo) siguiendo `GIS/data/review/GUIA_DIGITALIZACION_MANUAL.md` e importarlos con `scripts/review.py import-geojson`. |

## 2. Integración final y entrega cartográfica (P0 — tras desbloquear lo anterior)

| # | Pendiente | Estimación | Criterio de cierre |
|---|---|---|---|
| 4 | **Completar adaptador transaccional `--execute` en `GIS/scripts/import_data.py`** | 1.5–2 h | Validar nombres exactos de tablas/columnas del SQL oficial, usar rol con permisos de escritura controlada, transacciones con rollback e idempotencia por `codigo`, con `grupo_id=18`. Ejecutar solo con autorización expresa. |
| 5 | **Validación integral en modo `DATA_SOURCE=postgis` y prueba interactiva en navegador** | 1–1.5 h | Cambiar a `DATA_SOURCE=postgis`, comprobar que `http://localhost:5173` carga capas reales desde Supabase (sin candidatos pendientes), verificar MultiPolygon/agujeros, búsqueda, filtros, ficha, tabla y vista móvil en navegador real. |
| 6 | **Exportación académica definitiva y plano final en ArcMap/QGIS** | 2–3 h | Ejecutar `export_data.py --layer all --format all` sobre datos confirmados, verificar `.shp/.shx/.dbf/.prj/.cpg` + CSV + GeoJSON + `export_provenance.json`, y elaborar el plano con los 9 elementos obligatorios (`GIS/cartography/GUIA_PLANO_FINAL.md`). |
| 7 | **Ensayo de exposición y respaldo** | 1 h | Ensayar demostración en vivo (web + consulta espacial + edición/exportación SIG) y guardar respaldo del plano y capas exportadas. |

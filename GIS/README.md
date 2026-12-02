# Herramientas GIS (Grupo 18)

Ejecutar desde `Proyecto/` con `docker compose run --rm gis python scripts/<comando>.py`. Servicio bajo perfil `tools` sin servidor HTTP ni puertos expuestos. Python 3.12 con GeoPandas 1.0.1, Shapely 2.0.6, PyProj 3.7.0 y Pyogrio 0.10.0.

## Orden de ejecución

1. `validate.py` — Calcula SHA-256, valida coordenadas WGS84, anillos cerrados, duplicados OSM y validez topológica OGC con Shapely (sin reparar silenciosamente).
2. `review.py init` / `review.py set` / `review.py import-csv` / `review.py prepare-qgis` — Gestiona revisiones humanas persistentes en `data/review/review_manifest.json`, digitalizaciones manuales en `data/review/digitized/` y capas de trabajo para QGIS/ArcMap en `data/review/qgis_work/`.
3. `classify.py` — Combina validación OSM con `review_manifest.json` **sin sobrescribir revisiones humanas** y genera `classified.geojson`, `candidates.geojson`, `confirmed.geojson`, `discarded.geojson`, `rejected.geojson` y `provenance_manifest.json`.
4. `transform.py` — Promueve `Polygon -> MultiPolygon` preservando agujeros, calcula `area_m2` / `longitud_m` con `WGS84 Geod` únicamente sobre registros confirmados (nunca sobre puntos) y genera `transformed_pending.geojson` y `transformed_confirmed.geojson`.
5. `import_data.py` — Ejecuta `dry-run` por capa (`area`, `edificio`, `punto_interes`, `via`). El modo `--execute` permanece bloqueado hasta instalar y validar el SQL común en Supabase con autorización expresa.
6. `export_data.py --layer all --format all` — Exporta por separado `areas`, `edificios`, `puntos_interes` y `vias` en GeoJSON, CSV y Shapefile (`EPSG:4326`, campos <= 10 caracteres) + `export_provenance.json`. Rechaza exportaciones vacías o sin evidencia confirmada.

## Estado verificado

- Raw inmutable (`data/raw/campos_deportivos_osm_raw.geojson`): 515 elementos válidos OGC (507 `Polygon`, 7 `Point`, 1 `LineString`, 0 inválidos, 0 duplicados).
- 515 pendientes, 1 candidato nominal (`node/4062511758`), 0 confirmados, 0 descartados.
- Guía del plano final ArcMap/QGIS disponible en `cartography/GUIA_PLANO_FINAL.md`.

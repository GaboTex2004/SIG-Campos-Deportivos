# Herramientas GIS (Grupo 18)

Ejecutar desde `Proyecto/` con `docker compose run --rm gis python scripts/<comando>.py`. Servicio bajo perfil `tools` sin servidor HTTP ni puertos expuestos. Python 3.12 con GeoPandas 1.0.1, Shapely 2.0.6, PyProj 3.7.0 y Pyogrio 0.10.0. **Se usa geometría real por capa** (corrección 2026-12-04): `MultiPolygon` en áreas/edificios, `Point` en puntos de interés y `LineString` en vías; no se convierten puntos/líneas con buffers inventados.

## Orden de ejecución

1. `validate.py` — Calcula SHA-256, valida coordenadas WGS84, anillos cerrados, duplicados OSM y validez topológica OGC con Shapely (sin reparar silenciosamente).
2. `extract_vallecito.py` — Extracción puntual Overpass para el entorno de UAGRM El Vallecito (`way/352339564`, bbox `-17.703,-63.152,-17.692,-63.138`) guardada aparte en `data/raw/vallecito/campos_deportivos_vallecito_raw.geojson` sin modificar el raw original.
3. `spatial_select.py` — Carga fuentes crudas deduplicadas por `@id`, valida `EPSG:4326` y topología de límites candidatos (`data/raw/boundaries/limites_universitarios_osm_raw.geojson`), calcula `area_m2_preliminar` en `EPSG:32720` solo para polígonos (`null` para puntos), clasifica en `contenido`, `intersectado`, `cercano` y `exterior` sin confirmar propiedad ni modificar `review_manifest.json` ni clasificar automáticamente `sports_centre` como edificio.
3. `review.py init` / `set` / `import-csv` / `import-geojson` / `prepare-qgis` — Gestiona revisiones humanas persistentes en `data/review/review_manifest.json`, digitalizaciones manuales de QGIS/ArcMap (ver `data/review/GUIA_DIGITALIZACION_MANUAL.md` y `data/review/plantilla_digitalizacion_grupo18.csv`) y capas de trabajo + previsualización HTTP interna con `https://tile.openstreetmap.org/{z}/{x}/{y}.png`.
4. `classify.py` — Combina validación OSM con `review_manifest.json` **sin sobrescribir revisiones humanas** y genera `classified.geojson`, `candidates.geojson`, `confirmed.geojson`, `discarded.geojson`, `rejected.geojson` y `provenance_manifest.json`.
5. `transform.py` — Promueve `Polygon -> MultiPolygon` solo en `area`/`edificio` preservando agujeros, exige `Point` en puntos de interés y `LineString` en vías; calcula `area_m2` con `WGS84 Geod` sobre polígonos confirmados y `longitud_m` geodésica en vías confirmadas. Nunca inventa superficies ni anchos. Genera `transformed_pending.geojson` y `transformed_confirmed.geojson`.
6. `reconcile_osm.py` — Genera un informe de auditoría OSM vs digitalización (`data/review/digitized/osm_reconciliation_report.{json,md}`). La coincidencia espacial es referencial y **no confirma** pertenencia a la UAGRM.
7. `import_data.py` — Ejecuta `dry-run` por capa (`area`, `edificio`, `punto_interes`, `via`) validando el tipo geométrico correcto. El modo `--execute` es transaccional e idempotente por `codigo`, pero exige `DATABASE_URL` y autorización explícita (`SIG_ALLOW_DB_WRITE=1`) además del esquema instalado.
8. `export_data.py --layer all --format all` — Exporta por separado `areas`, `edificios`, `puntos_interes` y `vias` en GeoJSON, CSV y Shapefile (`EPSG:4326`, campos <= 10 caracteres) + `export_provenance.json`. Rechaza exportaciones vacías o sin evidencia confirmada.

## Previsualización HTTP local (sin abrir `file:///`)

```powershell
docker compose run --rm -p 127.0.0.1:8085:8085 gis python -m http.server 8085 --bind 0.0.0.0 --directory data/review
# Abrir: http://127.0.0.1:8085/preview_candidatos_trabajo.html
```

## Estado verificado (cierre Día 1)

- Raw principal inmutable (`data/raw/campos_deportivos_osm_raw.geojson`, SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`): 515 elementos válidos OGC (507 `Polygon`, 7 `Point`, 1 `LineString`, 0 inválidos, 0 duplicados).
- Extracción complementaria El Vallecito (`data/raw/vallecito/campos_deportivos_vallecito_raw.geojson`, SHA-256 `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a`): 19 elementos OSM (0 duplicados con el raw principal; **534 totales**).
- Selección espacial real (3 límites candidatos OSM): **26 candidatos espaciales** (`13 contenido`, `0 intersectado`, `13 cercano` <= 150 m, `508 exterior`; 21 de Campus/CU + 5 de El Vallecito), **0 confirmados**, **0 descartados**.
- **Digitalización Google Earth (2026-12-04):** 15 instalaciones de Campus/CU (13 `area` + 2 `edificio`) marcadas como `pendiente` en `data/review/review_manifest.json`; `MultiPolygon` válidas, sin autointersecciones ni solapes, **0 confirmadas**. Informe: `data/review/digitized/campus_modulos_15_informe.md`; reconciliación OSM referencial en `data/review/digitized/osm_reconciliation_report.md`.
- Auditoría de duplicados y solapamientos en `../Docs/AUDITORIA_DUPLICADOS_GIS.md`; guía del plano final ArcMap/QGIS en `cartography/GUIA_PLANO_FINAL.md`.

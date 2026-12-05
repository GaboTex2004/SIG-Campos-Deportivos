# Accesos (`Point`) y Senderos/Vías (`LineString`) — Extracción OSM y Guía de Verificación

- **Fecha de extracción:** `2026-12-05T05:34:21Z`
- **Fuente:** `Overpass API (https://lz4.overpass-api.de/api/interpreter)` (OpenStreetMap ODbL)
- **Consulta guardada:** `GIS/data/raw/access_paths/overpass_access_paths.ql`
- **Archivo raw inmutable independiente:** `GIS/data/raw/access_paths/accesos_senderos_osm_raw.geojson`
- **Estado:** `PRELIMINAR / PENDIENTE` (`0` confirmados; ningún camino cercano se asume automáticamente de la UAGRM).

## Resultados obtenidos

- **Accesos candidatos (`Point` — `entrance` / `barrier=gate` dentro o ≤ 40 m del límite):** `32` (`26` a ≤ 150 m de instalaciones deportivas) · por sede: `{'CU': 24, 'CAMPUS': 6, 'VALLECITO': 2}`.
- **Senderos y vías candidatas (`LineString` — `footway|path|pedestrian|steps|service` dentro o ≤ 40 m del límite):** `399` (`360` a ≤ 150 m de instalaciones deportivas) · por sede: `{'CU': 245, 'VALLECITO': 29, 'CAMPUS': 125}`.
- **Geometrías inválidas rechazadas:** `0` · **Exteriores descartados (> 40 m):** `19`.

## Capas de trabajo generadas (`GIS/data/review/access_paths/`)

- `candidatos_accesos_osm_work.{geojson,csv,shp}` — puntos (`Point`, `EPSG:4326`), sin buffers inventados.
- `candidatos_senderos_osm_work.{geojson,csv,shp}` — ejes lineales (`LineString`, `EPSG:4326`), con longitud geodésica real (`LONG_M`).

## Cómo verificar y digitalizar accesos/senderos faltantes en ArcMap 10.8 / QGIS

1. Abrir `candidatos_accesos_osm_work.shp` y `candidatos_senderos_osm_work.shp` junto con `areas_preliminar.shp` y `edificios_preliminar.shp`.
2. Filtrar inicialmente `CERCA_DEP = 'S'` y `REL_SEDE IN ('contenido', 'intersectado')` para revisar accesos y senderos ligados a campos deportivos.
3. Conservar únicamente los accesos reales (`CU-ENT01`, `CAMPUS-ENT01`, etc.) y senderos peatonales reales (`CU-V001`, etc.) verificados en campo; borrar calles externas municipales.
4. Si faltan entradas o pasillos hacia una cancha/coliseo, digitalizar `Point` exacto en el umbral real y `LineString` siguiendo el eje real (con *snapping* en cruces; jamás convertir polígonos en vías ni crear buffers).
5. Importar al flujo controlado de revisión (dry-run primero):
```powershell
docker compose run --rm gis python scripts/review.py import-arcgis --input <accesos_verificados.shp> --entity-type punto_interes --reviewer g18-campo
docker compose run --rm gis python scripts/review.py import-arcgis --input <senderos_verificados.shp> --entity-type via --reviewer g18-campo
```

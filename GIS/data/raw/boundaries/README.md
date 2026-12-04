# Límites universitarios candidatos (entrada para selección espacial)

Guardar aquí el archivo GeoJSON de polígonos de límites universitarios obtenidos vía Overpass o fuente institucional:

- **Ruta esperada:** `GIS/data/raw/boundaries/limites_universitarios_osm_raw.geojson`
- **CRS obligatorio:** WGS 84 (`EPSG:4326`).
- **Geometrías válidas:** Únicamente `Polygon` o `MultiPolygon` topológicamente válidos (sin autointersecciones ni anillos abiertos).

> **Regla importante:** Si el archivo proviene de OpenStreetMap / Overpass, contiene **candidatos a límites universitarios**, no límites oficiales confirmados. La selección espacial (`scripts/spatial_select.py`) clasifica las 515 instalaciones deportivas en `contenido`, `intersectado`, `cercano` y `exterior` para acelerar la revisión en QGIS/ArcMap, pero **jamás** confirma automáticamente pertenencia UAGRM ni modifica `GIS/data/review/review_manifest.json`.

## Cobertura verificada del GeoJSON deportivo original (`2026-12-02`)

Extensión del GeoJSON deportivo original (`campos_deportivos_osm_raw.geojson`):
`oeste=-63.204923, sur=-17.790084, este=-63.174980, norte=-17.760101`.

| Recinto (candidato OSM) | OSM ID | BBox (`oeste, sur, este, norte`) | Cubierto por raw deportivo | Acción requerida |
|---|---|---|---|---|
| Campus Universitario UAGRM | `way/165843591` | `-63.193373, -17.779753, -63.190086, -17.775013` | Sí (completo) | Revisar candidatos en campo / QGIS |
| Ciudadela Universitaria UAGRM | `way/326801503` | `-63.198996, -17.779098, -63.192464, -17.772815` | Sí (completo) | Revisar candidatos en campo / QGIS |
| UAGRM El Vallecito | `way/352339564` | `-63.149119, -17.700379, -63.140924, -17.695069` | **No** (fuera de extensión original) | Extracción complementaria ejecutada en `GIS/data/raw/vallecito/campos_deportivos_vallecito_raw.geojson` (19 OSM; **5 candidatos**: 2 `contenido` + 3 `cercano`) |

## Comando de ejecución (desde `Proyecto/`)

```powershell
docker compose run --rm gis python scripts/spatial_select.py --buffer-m 150
docker compose run --rm gis python scripts/review.py prepare-qgis
```

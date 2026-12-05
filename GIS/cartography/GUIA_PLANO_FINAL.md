# Guía de elaboración del plano final (ArcMap 10.8 / QGIS) — Grupo 18

Este documento guía la preparación del plano cartográfico académico del proyecto **SIG Deportivo UAGRM (INF442-SA, Grupo 18)** a partir de las capas verificadas y exportadas por el pipeline GIS.

> **Importante:** No se debe generar ni presentar un plano oficial usando candidatos pendientes sin verificación de pertenencia a la UAGRM. Primero confirmar registros con evidencia en `GIS/data/review/review_manifest.json` y ejecutar `classify.py` → `transform.py` → `export_data.py`.

## 1. Capas de entrada (exportadas en EPSG:4326)

Ejecutar desde `Proyecto/`:
```powershell
docker compose run --rm gis python scripts/classify.py
docker compose run --rm gis python scripts/transform.py
docker compose run --rm gis python scripts/export_data.py --layer all --format all
```

Archivos generados en `GIS/cartography/exports/` (cuando existan registros confirmados):
- `areas.shp` (`.shp`, `.shx`, `.dbf`, `.prj`, `.cpg`) + `areas.csv` + `areas.geojson` — **Campos deportivos abiertos** (MultiPolygon).
- `edificios.shp` + `edificios.csv` + `edificios.geojson` — **Coliseos y gimnasios techados** (MultiPolygon).
- `puntos_interes.shp` + `puntos_interes.csv` + `puntos_interes.geojson` — **Entradas y servicios verificados** (Point).
- `vias.shp` + `vias.csv` + `vias.geojson` — **Senderos y vías de acceso** (LineString con longitud real).
- `export_provenance.json` — Trazabilidad, SHA-256 de fuente OSM y evidencias.

## 2. Sistema de referencia y simbología del esquema propio (modelo mixto)

- **CRS de entrega:** WGS 84 (`EPSG:4326` / `GCS_WGS_1984`). Para impresión métrica en layout puede proyectarse el Data Frame en UTM Zona 20S (`EPSG:32720`) manteniendo los Shapefiles fuente en `EPSG:4326`.
- **Modelo geométrico mixto (no mezclar geometrías en un mismo Shapefile ni inventar buffers):**
  - `area` (**MultiPolygon** — `areas.shp`): campos abiertos (`CANCHA_FUTBOL`, `CANCHA_MULTIPLE`, `PISTA_ATLETISMO`, `PISCINA`, `ESTADIO`, `CENTRO_DEPORTIVO`, `ESTACION_FITNESS`): relleno verde `#1A7F37` (transparencia 35–45%), borde `#14532D`.
  - `edificio` (**MultiPolygon** — `edificios.shp`, `uso = deportivo`): coliseos y gimnasios techados: relleno azul `#1D4ED8` (transparencia 30%), borde `#1E3A8A`.
  - `punto_interes` (**Point** — `puntos_interes.shp`, nunca polígono ni buffer):
    - `acceso` (`ENTRADA`, `RAMPA`, `GRADAS`): marcador puntual `#24292F` con halo blanco.
    - `servicios_basicos` (`SANITARIO`, `SERVICIO`, `BEBEDERO`): marcador puntual `#0969DA`.
    - `seguridad` (`SEGURIDAD`, `EXTINTOR`, `SALIDA_EMERGENCIA`): marcador puntual `#D1242F`.
  - `via` (**LineString** — `vias.shp`, eje real con `longitud_m` geodésica, nunca huella poligonal inventada):
    - `peatonal` (`SENDERO`, `ACERA`, `PASILLO_TECHADO`): línea discontinua `#A0522D`, grosor 1.5–2 pt.
    - `vehicular` (`CALLE`, `VIA_INTERNA`): línea continua `#444C56`, grosor 2 pt.

> **Estado actual de accesos y senderos:** La extracción deportiva inicial contenía `0` entradas (`punto_interes`) y `0` senderos deportivos (`via`). Mediante extracción Overpass dedicada y acotada a las 3 sedes (`scripts/extract_access_paths.py`, ver `GIS/data/review/access_paths/GUIA_ACCESOS_Y_SENDEROS.md`), se obtuvieron **`32` puntos candidatos de acceso (`Point`)** y **`399` tramos candidatos de senderos/vías (`LineString`)** en estado `pendiente` (`0` confirmados). Todos los Shapefiles preliminares y de trabajo fueron verificados con **ArcPy (ArcGIS Desktop 10.8)** con `0` errores geométricos (`CheckGeometry`). Ninguna capa pendiente debe publicarse como oficial sin verificación previa; si una capa confirmada sigue vacía, se documenta como pendiente y nunca se rellena con geometrías inventadas.

## 3. Elementos obligatorios del plano final

Verificar que la composición de impresión (Layout View en ArcMap / Diseñador de impresión en QGIS) incluya todos los elementos exigidos:

1. **Título:** *Mapa de Infraestructura Deportiva — Universidad Autónoma Gabriel René Moreno (UAGRM)*.
2. **Mapa principal:** Capas verificadas sobre mapa base o límites de sede con etiquetas legibles por `CODIGO` / `NOMBRE`.
3. **Leyenda:** Coherente con las categorías y colores del esquema propio (polígonos, puntos y líneas claramente diferenciados).
4. **Escala:** Barra de escala gráfica (metros) y escala numérica.
5. **Norte:** Flecha de norte cartográfico.
6. **Sistema de coordenadas:** Indicar explícitamente `WGS 84 (EPSG:4326)` en fuente y, si el layout se imprime en métrico, `UTM Zona 20S (EPSG:32720)`.
7. **Fuente de datos y licencias:** *Levantamiento de campo Grupo 18 (INF442-SA) y base OpenStreetMap contributors (ODbL)*. Antes de incluir trazados derivados de Google Earth Pro en el entregable definitivo, verificar sus términos de redistribución o usar la variante 100% OpenStreetMap (`areas_osm_only_preliminar.shp` → versión confirmada).
8. **Tabla de infraestructura:** Vinculada por `CODIGO` (desde `areas.csv` / `edificios.csv`) incluyendo código, nombre, sede, tipo, material y superficie real en `m²` (`ST_Area(geom::geography)` / WGS84 Geod).
9. **Identificación:** *Universidad Autónoma Gabriel René Moreno · Materia: INF442-SA · Grupo 18 (Campos Deportivos)*.
10. **Fecha de elaboración:** Fecha real de exportación/emisión del plano.

> **Guía detallada para ArcMap 10.8 y ArcGIS Pro:** consulta [Docs/GUIA_ARCGIS_ARCMAP_PRO.md](../../Docs/GUIA_ARCGIS_ARCMAP_PRO.md) para el paso a paso completo de apertura de Shapefiles, consulta de tabla de atributos, simbología, clasificación, composición del plano y retorno controlado de correcciones (`scripts/review.py import-arcgis`). Consulta además el informe de paridad Web ↔ ArcGIS en [Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md](../../Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md).

## 4. Paquetes preliminares de trabajo vs. entrega definitiva

- **Comando único canónico Web + ArcGIS (regenera fuente canónica + todas las capas y ZIPs):**
```powershell
docker compose run --rm gis python scripts/sync_canonical.py
```
- **Entrega definitiva (solo confirmados con evidencia):** `GIS/cartography/exports/` (generado únicamente por `scripts/export_data.py --layer all --format all --boundaries data/raw/boundaries/limites_universitarios_osm_raw.geojson --with-zip` cuando existan registros `confirmado` en `review_manifest.json`).
- **Paquetes preliminares de trabajo (NO publicar como oficiales):** `GIS/cartography/preliminar/` (también descargables desde la web con **"Descargar paquete ArcGIS (.zip)"** en entorno de desarrollo):
  - `areas_preliminar.shp` (`28 MultiPolygon`: 13 digitalización manual + 15 OSM adicionales).
  - `edificios_preliminar.shp` (`2 MultiPolygon`: `CU-GIM01`, `CU-POLI01`).
  - `limites_universitarios_ref.shp` (`3 MultiPolygon`: `OFICIAL=N`, `ESTADO=REF_OSM`).
  - `areas_osm_only_preliminar.shp` (`25 MultiPolygon`: variante exclusivamente OSM ODbL).
  - `paquete_arcgis_preliminar_uagrm_g18.zip`, `paquete_arcgis_osm_only_preliminar_uagrm_g18.zip`, `preliminar_provenance.json` y `LEEME_PRELIMINAR.txt`.
- **Capas de trabajo para QGIS/ArcMap:**
```powershell
docker compose run --rm gis python scripts/review.py prepare-qgis
```
Abre los archivos de `GIS/data/review/qgis_work/` (`candidates_work.geojson`, `pending_polygons_work.geojson`, `pending_points_work.geojson`, `pending_lines_work.geojson`) y registra las decisiones verificadas mediante `scripts/review.py set`, `scripts/review.py import-csv` o `scripts/review.py import-geojson` (compatible también con el GeoJSON descargado tras editar la tabla temporal en la aplicación web).

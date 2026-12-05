# Informe de consistencia: Aplicación Web vs. Exportaciones ArcGIS

- **Fecha de verificación:** `2026-12-05T05:13:22Z`
- **Fuente web evaluada:** API en vivo (http://backend:8000/api/mapa/geojson?fuente=conciliado)
- **Estado global:** `CONSISTENTE (0 discrepancias)`
- **Estado del inventario:** `PRELIMINAR` (`0` instalaciones confirmadas con evidencia; `30` instalaciones únicas conciliadas pendientes + `3` límites universitarios referenciales OSM).
- **Sistema de referencia de intercambio:** `EPSG:4326` (WGS 84) · **Superficies:** `WGS84 Geod` (equivalente a PostGIS `ST_Area(geom::geography)`).

## 1. Explicación de conteos (por qué antes existía 41 vs. 30)

- **41 registros de origen** = `26` candidatos espaciales OpenStreetMap + `15` instalaciones digitalizadas manualmente en Google Earth Pro.
- Entre ambos conjuntos existen **11 registros OSM que representan el mismo espacio físico que 10 polígonos digitalizados** (incluyendo el *Estadio Universitario*, presente como punto OSM `node/4062511758`, polígono OSM `way/250692718` y polígono digitalizado `survey/CU-ESTADIO01`).
- Al conciliar desde la **única fuente canónica** (`GIS/data/canonical/`), se obtienen **30 instalaciones únicas** (`15` digitalizadas + `15` OSM adicionales, sin duplicar geometrías ni sumar superficies), que coinciden **1 a 1** entre la vista conciliada de la aplicación web y los Shapefiles de ArcGIS.
- Las fuentes originales (`26` OSM y `15` digitalizaciones) se conservan intactas y separables (incluyendo la variante 100% OSM de **25 polígonos** en `areas_osm_only_preliminar.shp`).

## 2. Resumen de paridad Web vs. ArcGIS

| Indicador | Web | ArcGIS | Estado |
|---|---:|---:|---|
| Instalaciones únicas conciliadas | 30 | 30 (`areas` + `edificios`) | OK |
| Tabla combinada ArcGIS | 30 | 30 | OK |
| Límites universitarios (referenciales OSM, `OFICIAL=N`) | 3 | 3 | OK |
| Códigos coincidentes exactos (código, nombre, sede, deporte, área, estado) | 30 / 30 | 30 / 30 | OK |
| Discrepancias detectadas | 0 | 0 esperadas | OK |

## 3. Verificación técnica de Shapefiles con GeoPandas

| Archivo | Filas | CRS | Geometrías | Válidas | `.shp/.shx/.dbf/.prj/.cpg` | CPG | Máx. col DBF |
|---|---:|---|---|---|---|---|---:|
| `areas_preliminar.shp` | 28 | `EPSG:4326` | Polygon: 28 | Sí | 5/5 | `UTF-8` | 8 |
| `edificios_preliminar.shp` | 2 | `EPSG:4326` | Polygon: 2 | Sí | 5/5 | `UTF-8` | 8 |
| `limites_universitarios_ref.shp` | 3 | `EPSG:4326` | Polygon: 3 | Sí | 5/5 | `UTF-8` | 7 |
| `campos_deportivos_combinados.shp` | 30 | `EPSG:4326` | Polygon: 30 | Sí | 5/5 | `UTF-8` | 8 |
| `areas_osm_only_preliminar.shp` | 25 | `EPSG:4326` | Polygon: 25 | Sí | 5/5 | `UTF-8` | 8 |

> **Capas vacías legítimas (no se inventan geometrías):** `puntos_interes` (`0` registros) y `via` (`0` registros), documentadas hasta completar el levantamiento real en campo/QGIS/ArcMap.

## 4. Comparación por código de instalación (30/30)

| Código | Capa | Sede | Nombre | Deporte | Área Web (m²) | Área ArcGIS (m²) | Fuente | Estado | Paridad |
|---|---|---|---|---|---:|---:|---|---|---|
| `CAMPUS-CANCHA01` | `area` | `CAMPUS` | Cancha de Fútbol Campus | Fútbol | 4394.80 | 4394.80 | `DIG_MANUAL` | `pendiente` | OK |
| `CAMPUS-CANCHA02` | `area` | `CAMPUS` | Polideportivo — Cancha de Fútbol Sala — Marcelo Quiroga | Fútbol de salón | 1519.75 | 1519.75 | `DIG_MANUAL` | `pendiente` | OK |
| `CAMPUS-EXT-CANCHA01` | `area` | `CAMPUS` | Cancha de fútbol aledaña 1 (CAMPUS) — candidato OSM | Fútbol | 353.67 | 353.67 | `OSM_ODBL` | `pendiente` | OK |
| `CAMPUS-POLI01` | `area` | `CAMPUS` | Polideportivo Facultad de Derecho | Multideportivo | 1630.00 | 1630.00 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-CANCHA01` | `area` | `CU` | Cancha de Futsal Arriba del Parqueo 2 | Fútbol de salón | 428.92 | 428.92 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-CANCHA02` | `area` | `CU` | Cancha de Fútbol Sala Arriba del Parqueo 1 | Fútbol de salón | 402.46 | 402.46 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-CANCHA03` | `area` | `CU` | Cancha Polifuncional de Futsal y Básquetbol | Fútbol de salón, Básquet | 587.40 | 587.40 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-CANCHA04` | `area` | `CU` | Cancha Polifuncional de Futsal y Básquetbol (2) | Fútbol de salón, Básquet | 400.11 | 400.11 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-CANCHA05` | `area` | `CU` | Cancha Sintética Facultad de Contaduría Pública | Fútbol | 2139.83 | 2139.83 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-CANCHA06` | `area` | `CU` | Cancha Sintética Facultad de Tecnología | Fútbol | 1036.84 | 1036.84 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-CANCHA07` | `area` | `CU` | Cancha Sintética Facultad de Veterinaria | Fútbol | 1368.60 | 1368.60 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-ESTADIO01` | `area` | `CU` | Cancha de Fútbol Estadio Universitario | Fútbol | 8922.33 | 8922.33 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-EXT-CANCHA01` | `area` | `CU` | Cancha de fútbol aledaña 1 (CU) — candidato OSM | Fútbol | 520.15 | 520.15 | `OSM_ODBL` | `pendiente` | OK |
| `CU-EXT-CANCHA02` | `area` | `CU` | Cancha de fútbol aledaña 2 (CU) — candidato OSM | Fútbol | 478.55 | 478.55 | `OSM_ODBL` | `pendiente` | OK |
| `CU-EXT-CANCHA03` | `area` | `CU` | Cancha de fútbol aledaña 3 (CU) — candidato OSM | Fútbol | 675.85 | 675.85 | `OSM_ODBL` | `pendiente` | OK |
| `CU-FITNESS01` | `area` | `CU` | Parque de Calistenia | Ejercicio | 117.26 | 117.26 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-FITNESS02` | `area` | `CU` | Parque de Calistenia 2 | Ejercicio | 415.66 | 415.66 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-GIM01` | `edificio` | `CU` | Gimnasio Universitario | Ejercicio | 693.39 | 693.39 | `DIG_MANUAL` | `pendiente` | OK |
| `CU-PISC01` | `area` | `CU` | Piscina aledaña 1 (CU) — candidato OSM | Natación | 14.87 | 14.87 | `OSM_ODBL` | `pendiente` | OK |
| `CU-PISC02` | `area` | `CU` | Piscina aledaña 2 (CU) — candidato OSM | Natación | 30.37 | 30.37 | `OSM_ODBL` | `pendiente` | OK |
| `CU-PISC03` | `area` | `CU` | Piscina aledaña 3 (CU) — candidato OSM | Natación | 56.38 | 56.38 | `OSM_ODBL` | `pendiente` | OK |
| `CU-PISC04` | `area` | `CU` | Piscina aledaña 4 (CU) — candidato OSM | Natación | 10.52 | 10.52 | `OSM_ODBL` | `pendiente` | OK |
| `CU-PISC05` | `area` | `CU` | Piscina aledaña 5 (CU) — candidato OSM | Natación | 31.35 | 31.35 | `OSM_ODBL` | `pendiente` | OK |
| `CU-PISC06` | `area` | `CU` | Piscina aledaña 6 (CU) — candidato OSM | Natación | 35.33 | 35.33 | `OSM_ODBL` | `pendiente` | OK |
| `CU-POLI01` | `edificio` | `CU` | Polideportivo UAGRM | Multideportivo | 3942.78 | 3942.78 | `DIG_MANUAL` | `pendiente` | OK |
| `VAL-CANCHA01` | `area` | `VALLECITO` | Cancha de fútbol — UAGRM El Vallecito (candidato OSM) | Fútbol | 6822.02 | 6822.02 | `OSM_ODBL` | `pendiente` | OK |
| `VAL-EXT-CANCHA01` | `area` | `VALLECITO` | Cancha de fútbol aledaña 1 (VAL) — candidato OSM | Fútbol | 7271.34 | 7271.34 | `OSM_ODBL` | `pendiente` | OK |
| `VAL-EXT-CANCHA02` | `area` | `VALLECITO` | Cancha polifuncional aledaña 2 (VAL) — candidato OSM | Multideportivo | 557.75 | 557.75 | `OSM_ODBL` | `pendiente` | OK |
| `VAL-EXT-CANCHA03` | `area` | `VALLECITO` | Cancha polifuncional aledaña 3 (VAL) — candidato OSM | Multideportivo | 539.51 | 539.51 | `OSM_ODBL` | `pendiente` | OK |
| `VAL-POLI01` | `area` | `VALLECITO` | Centro deportivo — UAGRM El Vallecito (candidato OSM) | Multideportivo | 1662.98 | 1662.98 | `OSM_ODBL` | `pendiente` | OK |

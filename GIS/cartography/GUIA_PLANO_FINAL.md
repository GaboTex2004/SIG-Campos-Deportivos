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
- `puntos_interes.shp` + `puntos_interes.csv` + `puntos_interes.geojson` — **Entradas y servicios verificados** (MultiPolygon con huella real).
- `vias.shp` + `vias.csv` + `vias.geojson` — **Senderos y vías de acceso** (MultiPolygon con ancho/área real).
- `export_provenance.json` — Trazabilidad, SHA-256 de fuente OSM y evidencias.

## 2. Sistema de referencia y simbología del esquema propio

- **CRS de entrega:** WGS 84 (`EPSG:4326` / `GCS_WGS_1984`). Para impresión métrica en layout puede proyectarse el Data Frame en UTM Zona 20S (`EPSG:32720`) manteniendo los Shapefiles fuente en `EPSG:4326`.
- **Simbología oficial:**
  - `area` (`deportivo`: `CANCHA_FUTBOL`, `CANCHA_MULTIPLE`, `PISTA_ATLETISMO`, `PISCINA`): relleno verde `#1A7F37` (transparencia 35–45%), borde `#14532D`.
  - `edificio` (`uso = deportivo`): relleno azul `#1D4ED8` (transparencia 30%), borde `#1E3A8A`.
  - `punto_interes` (huella poligonal):
    - `acceso` (`ENTRADA`, `RAMPA`, `GRADAS`): relleno `#24292F` con borde más oscuro.
    - `servicios_basicos` (`SANITARIO`, `BEBEDERO`): relleno `#0969DA`.
    - `seguridad` (`EXTINTOR`, `BOTIQUIN`, `SALIDA_EMERGENCIA`): relleno `#D1242F`.
  - `via` (huella poligonal):
    - `peatonal` (`SENDERO`, `ACERA`, `PASILLO_TECHADO`): relleno `#A0522D` con transparencia.
    - `vehicular` (`VIA_INTERNA`, `CALLE`): relleno `#444C56` con transparencia.

## 3. Elementos obligatorios del plano final

Verificar que la composición de impresión (Layout View en ArcMap / Diseñador de impresión en QGIS) incluya todos los elementos exigidos:

1. **Título:** *Mapa de Infraestructura Deportiva — Universidad Autónoma Gabriel René Moreno (UAGRM)*.
2. **Mapa principal:** Capas verificadas sobre mapa base o límites de sede con etiquetas legibles por `CODIGO` / `NOMBRE`.
3. **Leyenda:** Coherente con las categorías y colores del esquema propio.
4. **Escala:** Barra de escala gráfica (metros) y escala numérica.
5. **Norte:** Flecha de norte cartográfico.
6. **Fuente de datos:** *Levantamiento de campo Grupo 18 (INF442-SA) y base OpenStreetMap contributors (ODbL)*.
7. **Tabla de infraestructura:** Vinculada por `CODIGO` (desde `areas.csv` / `edificios.csv`) incluyendo código, nombre, sede, tipo, material y superficie real en `m²` (`ST_Area(geom::geography)` / WGS84 Geod).
8. **Identificación:** *Universidad Autónoma Gabriel René Moreno · Materia: INF442-SA · Grupo 18 (Campos Deportivos)*.
9. **Fecha de elaboración:** Fecha real de exportación/emisión del plano.

## 4. Capas de trabajo previas a la confirmación (no publicar)

Para digitalizar polígonos o revisar candidatos en QGIS/ArcMap antes de confirmar:
```powershell
docker compose run --rm gis python scripts/review.py prepare-qgis
```
Abre los archivos de `GIS/data/review/qgis_work/` (`candidates_work.geojson`, `pending_polygons_work.geojson`, `pending_points_work.geojson`, `pending_lines_work.geojson`) y registra las decisiones verificadas mediante `scripts/review.py set` o `scripts/review.py import-csv`.

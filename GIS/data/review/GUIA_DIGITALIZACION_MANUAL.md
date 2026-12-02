# Procedimiento de digitalización manual e incorporación (Grupo 18)

Esta guía describe cómo incorporar geometrías reales digitalizadas en **QGIS** o **ArcMap** al flujo oficial del proyecto **SIG Deportivo UAGRM (Grupo 18)** preservando trazabilidad, evidencia y compatibilidad con el modelo común.

> **Regla estricta:** No inventar instalaciones, coordenadas ni evidencias. Solo usar estado `confirmado` cuando exista verificación real de campo o fuente institucional documentada.

---

## 1. Requisitos de la geometría digitalizada

- **Formato:** GeoJSON (`.geojson`), UTF-8.
- **Sistema de referencia:** WGS 84 (`EPSG:4326` / `GCS_WGS_1984`).
- **Tipo geométrico por capa:**
  - `area` (canchas abiertas, pistas, piscinas): `Polygon` o `MultiPolygon` válido (si hay islas/agujeros, el pipeline preserva los anillos interiores y promueve `Polygon -> MultiPolygon`).
  - `edificio` (coliseos, gimnasios techados): `Polygon` o `MultiPolygon` válido.
  - `punto_interes` (entradas, sanitarios, bebederos, extintores): `Point`.
  - `via` (senderos y vías de acceso): `LineString`.
- **Ubicación recomendada de trabajo:** Guardar los archivos exportados desde QGIS/ArcMap dentro de `GIS/data/review/digitized/`.

---

## 2. Plantilla de atributos compatible con el modelo común

Plantilla vacía lista en `GIS/data/review/plantilla_digitalizacion_grupo18.csv` (sin registros inventados). También pueden cargarse estos atributos directamente en la tabla de atributos del GeoJSON en QGIS/ArcMap:

| Campo | Obligatorio al confirmar | Valores / Convención |
|---|---|---|
| `record_id` | Sí (automático `survey/<CODIGO>` en `import-geojson`) | `node/<id>`, `way/<id>`, `relation/<id>` o `survey/<CODIGO>` |
| `status` (`estado`) | Sí | `pendiente`, `confirmado` o `descartado` |
| `entity_type` (`entidad`) | Sí | `area`, `edificio`, `punto_interes`, `via` |
| `codigo` | Sí | Solo mayúsculas, números y guiones (ej. `CU-CANCHA01`, `CU-COL01`, `CU-ENT01`, `CU-V001`) |
| `nombre` | Recomendado | Nombre verificado de la instalación |
| `sede` | Sí | Código de sede en mayúsculas (`CAMPUS`, `CU`, `VALLECITO`, `MUSEO`, etc.) |
| `tipo` | Sí (`area`, `punto_interes`, `via`) | `CANCHA_FUTBOL`, `CANCHA_MULTIPLE`, `PISTA_ATLETISMO`, `PISCINA`, `ENTRADA`, `SANITARIO`, `SENDERO`, etc. |
| `material` (`superficie`) | Opcional | `cesped_natural`, `cesped_sintetico`, `cemento`, `tierra`, `pavimento`, `ripio` |
| `acceso` | Opcional (`area`) | `publico` o `restringido` |
| `evidence` (`evidencia`) | **Sí** | Descripción trazable de verificación (acta, foto de campo, documento institucional) |
| `verified_at` (`verificado`) | **Sí** | Fecha `YYYY-MM-DD` |
| `notes` (`nota`) | Opcional | Observaciones relevantes |
| `reviewer` (`revisor`) | Recomendado | Identificador interno no sensible (ej. `g18-rev1`) |
| `osm_origin` | Opcional | ID OSM de origen si el polígono deriva de un punto/objeto OSM (ej. `node/4062511758`) |
| `geometry_file` | Para CSV / `set` | Ruta relativa dentro de `GIS/` al archivo GeoJSON (ej. `data/review/digitized/cancha01.geojson`) |
| `grupo_id` (`GRUPO`) | Sí | Siempre `18` |

---

## 3. Procedimiento exacto (ejecutar desde `Proyecto/`)

### Opción A — Incorporar una cancha individual (`review.py set`)

```powershell
docker compose run --rm gis python scripts/review.py set `
  --id survey/<CODIGO> `
  --status confirmado `
  --entity-type area `
  --codigo <CODIGO> `
  --nombre "<Nombre verificado>" `
  --sede <SEDE> `
  --tipo <TIPO> `
  --material <MATERIAL> `
  --acceso <publico|restringido> `
  --evidence "<Evidencia verificable>" `
  --verified-at <YYYY-MM-DD> `
  --notes "<Observaciones>" `
  --reviewer g18-rev1 `
  --osm-origin <node/way/relation opcional> `
  --geometry-file data/review/digitized/<archivo>.geojson
```

### Opción B — Incorporar varias geometrías desde un GeoJSON exportado por QGIS/ArcMap (`review.py import-geojson`)

Exporta tu capa digitalizada en QGIS/ArcMap como GeoJSON en `EPSG:4326` dentro de `GIS/data/review/digitized/<capa>.geojson` con los atributos de la tabla anterior y ejecuta:

```powershell
docker compose run --rm gis python scripts/review.py import-geojson `
  --input data/review/digitized/<capa>.geojson `
  --entity-type area `
  --reviewer g18-rev1
```

### Opción C — Incorporar revisiones en lote desde CSV (`review.py import-csv`)

Copia `GIS/data/review/plantilla_digitalizacion_grupo18.csv` (o edita `GIS/data/review/qgis_work/spatial_candidates_review.csv`), llena solo registros verificados y ejecuta:

```powershell
docker compose run --rm gis python scripts/review.py import-csv `
  --input data/review/<tu_archivo_revisado>.csv
```

---

## 4. Clasificar, transformar, verificar dry-run y exportar

Después de registrar cualquier revisión o digitalización en `review_manifest.json` (que nunca es sobrescrito):

```powershell
# 1. Reclasificar preservando revisiones humanas y generando confirmed.geojson
docker compose run --rm gis python scripts/classify.py

# 2. Transformar (Polygon -> MultiPolygon con agujeros, área/longitud geodésica WGS84 solo en confirmados)
docker compose run --rm gis python scripts/transform.py

# 3. Verificar elegibilidad de importación (dry-run; no escribe en Supabase)
docker compose run --rm gis python scripts/import_data.py

# 4. Exportar capas confirmadas para ArcMap/QGIS (GeoJSON, CSV y Shapefile EPSG:4326)
docker compose run --rm gis python scripts/export_data.py --layer all --format all
```

Las salidas exportadas se guardan en `GIS/cartography/exports/` junto con `export_provenance.json`. Seguir `GIS/cartography/GUIA_PLANO_FINAL.md` para montar el plano cartográfico definitivo.

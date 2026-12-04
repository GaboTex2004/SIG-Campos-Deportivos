# Informe de digitalización — Campus y Módulos (15 instalaciones)

**Fecha:** 2026-12-03
**Fuente:** 15 archivos KML de Google Earth Pro entregados por el Grupo 18 en `GIS/data/incoming/google_earth/`.
**Salida normalizada:** `campus_modulos_15.geojson` (EPSG:4326, `MultiPolygon` en las 15, por ser áreas/edificios).
**Estado:** las 15 quedaron importadas en `review_manifest.json` como **`pendiente`**. **0 confirmadas**, **0 descartadas**.

## 1. Archivos recibidos

- 16 archivos KML/KMZ.
- `Polideportivo UAGRM.kmz` es duplicado de `Polideportivo UAGRM.kml`; se procesó una sola vez.
- Resultado: **15 instalaciones únicas**.

## 2. Validación geométrica

| Comprobación | Resultado |
|---|---|
| Features únicas | 15 |
| Códigos duplicados | 0 |
| Anillos cerrados | 15/15 |
| Geometrías válidas (Shapely) | 15/15 |
| Autointersecciones | 0 |
| Solapes entre polígonos | 0 |
| Sistema de referencia | EPSG:4326 |
| Tipo geométrico | `MultiPolygon` en las 15 (áreas/edificios) |
| Rango de superficies | 117,26 m² – 8 922,33 m² |

Las superficies se calcularon con `pyproj.Geod(ellps="WGS84")`. En el pipeline quedan como `area_m2_preliminar` hasta que el registro se confirme.

## 3. Inventario

| Código | Nombre | Sede | Capa | Superficie (m²) | Referencia OSM |
|---|---|---|---|---:|---|
| `CAMPUS-CANCHA01` | Cancha de Fútbol Campus | CAMPUS | `area` | 4 394,80 | `way/310183794` |
| `CAMPUS-CANCHA02` | Polideportivo — Cancha de Fútbol Sala — Marcelo Quiroga | CAMPUS | `area` | 1 519,75 | — |
| `CAMPUS-POLI01` | Polideportivo Facultad de Derecho | CAMPUS | `area` (provisional) | 1 630,00 | `way/310141580` (ver observación) |
| `CU-ESTADIO01` | Cancha de Fútbol Estadio Universitario | CU | `area` | 8 922,33 | `node/4062511758` |
| `CU-CANCHA01` | Cancha de Futsal Arriba del Parqueo 2 | CU | `area` | 428,92 | `way/1210825969` |
| `CU-CANCHA02` | Cancha de Fútbol Sala Arriba del Parqueo 1 | CU | `area` | 402,46 | `way/1210825968` |
| `CU-CANCHA03` | Cancha Polifuncional de Futsal y Básquetbol | CU | `area` | 587,40 | `way/1210825959` |
| `CU-CANCHA04` | Cancha Polifuncional de Futsal y Básquetbol (2) | CU | `area` | 400,11 | `way/1210826005` |
| `CU-CANCHA05` | Cancha Sintética Facultad de Contaduría Pública | CU | `area` | 2 139,83 | `way/315893186` |
| `CU-CANCHA06` | Cancha Sintética Facultad de Tecnología | CU | `area` | 1 036,84 | `way/250729700` |
| `CU-CANCHA07` | Cancha Sintética Facultad de Veterinaria | CU | `area` | 1 368,60 | `way/576077688` |
| `CU-FITNESS01` | Parque de Calistenia | CU | `area` | 117,26 | — |
| `CU-FITNESS02` | Parque de Calistenia 2 | CU | `area` | 415,66 | — |
| `CU-GIM01` | Gimnasio Universitario | CU | `edificio` | 693,39 | — |
| `CU-POLI01` | Polideportivo UAGRM | CU | `edificio` (provisional) | 3 942,78 | — |

**Total:** 13 `area` + 2 `edificio`.

## 4. Estado de revisión

- Todas las geometrías se importaron con `review.py import-geojson`.
- `record_id`: `survey/<codigo>`.
- `reviewer`: `g18-google-earth`.
- `status`: `pendiente`.
- `evidence`: vacío.
- `verified_at`: vacío.
- `notes`: incluye archivo KML de origen, coincidencia OSM referencial y la declaración del Grupo 18 del 2026-12-03.

La declaración del Grupo 18 se registró como contexto, **no como evidencia verificable**. Según `AGENTS.md`, para pasar a `confirmado` hace falta acta, foto de campo o documento institucional, más fecha y revisor.

## 5. Preflight del pipeline

Comandos ejecutados:

```text
classify.py  → 515 OSM + 15 levantamientos = 530 pendientes, 0 confirmados
transform.py → 530 transformados, 0 rechazados, 0 confirmados
import_data.py (muestra manual) → 15 filas: 13 area + 2 edificio
```

Errores del dry-run sobre las 15: **30**, todos esperados:

- 15 × `Evidencia de pertenencia confirmada ausente`.
- 15 × `Fecha de verificación (verified_at) ausente`.

No hay errores de geometría, código, sede, tipo ni `grupo_id`. El importador `--execute` sigue bloqueado y el esquema propio sigue sin instalarse en Supabase.

## 6. Observaciones que requieren decisión

1. **`CAMPUS-POLI01` y OSM:** el polígono coincide con `way/310141580`, que OSM nombra **“Cancha Municipal”** con `operator=gobierno`. El Grupo 18 declara que corresponde al Polideportivo de la Facultad de Derecho. Antes de publicarlo como UAGRM conviene una foto, acta o documento que resuelva la contradicción.
2. **Tipo de entidad:** `CAMPUS-POLI01` y `CU-POLI01` están provisionalmente como `area` y `edificio` respectivamente. Si el polígono dibuja la **huella del techo**, ambos deberían ser `edificio`; si dibuja la **cancha o losa abierta**, deberían ser `area`. `CU-GIM01` se mantiene como `edificio`.
3. **Atributos vacíos:** no se registraron `material`, `acceso`, capacidades ni nombres oficiales adicionales. No se inventaron.
4. **Cobertura:** el usuario declara que Campus y Módulos están completos. No se incluyó El Vallecito en esta entrega.

## 7. Para pasar a `confirmado`

Por cada instalación:

```powershell
python GIS/scripts/review.py set survey/CU-CANCHA01 confirmado `
  --entity-type area --codigo CU-CANCHA01 --nombre "Cancha ..." --sede CU `
  --tipo CANCHA_MULTIPLE --evidence "Acta/foto/documento ..." `
  --verified-at 2026-12-03 --reviewer g18-campo
```

Luego:

```text
classify.py → transform.py → import_data.py
```

Con evidencia y fecha, `transform.py` calcula `area_m2` geodésica y el dry-run deja de reportar los 30 errores.

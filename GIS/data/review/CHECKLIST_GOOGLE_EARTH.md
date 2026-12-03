# Checklist de digitalización con Google Earth — Grupo 18

> **Regla:** estos 26 registros son **candidatos OSM**, no instalaciones confirmadas. La cercanía o la contención espacial no prueban pertenencia UAGRM. Digitalizar sobre imagen satelital deja el registro en `pendiente`; para `confirmado` hace falta acta, foto de campo o documento institucional.

> **Actualización 2026-12-03:** el Grupo 18 ya digitalizó **15 instalaciones de Campus/CU** y las importó como `pendiente`. Esta lista queda como referencia OSM; El Vallecito está **diferido**. Ver `digitized/campus_modulos_15_informe.md`.

## 1. Cuántos y cuáles

La selección espacial produjo **26 candidatos**:

| Prioridad | Grupo | Cantidad | Qué hacer |
|---|---|---|---|
| 1 | Dentro del límite candidato (`contenido`) | 13 | Revisar y digitalizar primero; son los más probables. |
| 2 | A ≤ 150 m del límite (`cercano`) | 13 | Revisar visualmente; muchos pueden ser vecinos/privados. No asumir UAGRM. |

Lista de trabajo editable: `GIS/data/review/checklist_google_earth.csv`.

### Prioridad 1 — 13 candidatos `contenido`

| # | OSM | Sede probable | Tipo OSM | Deporte | Nombre OSM | Área preliminar (m²) | Observación |
|---|---|---|---|---|---|---|---|
| 1 | `way/310141580` | CAMPUS | sports_centre | soccer;basketball;volleyball | Cancha Municipal | 1 554,19 | El nombre dice “municipal”: verificar si es UAGRM. |
| 2 | `way/310183794` | CAMPUS | pitch | soccer | — | 5 939,85 | Cancha de fútbol. |
| 3 | `node/4062511758` | CU | stadium | multi | Estadio Universitario | — | Es un punto; digitalizar la huella real del estadio. |
| 4 | `way/1210825959` | CU | pitch | basketball | — | 596,43 | Cancha de básquet. |
| 5 | `way/1210825968` | CU | pitch | basketball | — | 1 175,94 | Cancha de básquet contigua. |
| 6 | `way/1210825969` | CU | pitch | basketball | — | 1 175,94 | Cancha de básquet contigua. |
| 7 | `way/1210826005` | CU | pitch | basketball | — | 475,66 | Cancha de básquet. |
| 8 | `way/250692718` | CU | pitch | soccer | — | 7 122,07 | Cancha de fútbol. |
| 9 | `way/250729700` | CU | pitch | soccer;basketball | — | 1 004,02 | Cancha múltiple. |
| 10 | `way/315893186` | CU | pitch | soccer | — | 1 892,64 | Cancha de fútbol. |
| 11 | `way/576077688` | CU | pitch | soccer | — | 1 323,06 | Cancha de fútbol. |
| 12 | `way/1098340800` | VALLECITO | sports_centre | multi | — | 1 661,66 | Centro deportivo. |
| 13 | `way/490056682` | VALLECITO | pitch | soccer | — | 6 816,61 | Cancha de fútbol. |

### Prioridad 2 — 13 candidatos `cercano` (verificar antes de mapear)

| # | OSM | Sede probable | Distancia (m) | Tipo OSM | Deporte | Área preliminar (m²) | Observación |
|---|---|---|---|---|---|---|---|
| 14 | `way/410580331` | CAMPUS | 111,44 | pitch | soccer | 353,39 | Verificar si está dentro del campus. |
| 15 | `way/1361963593` | CU | 142,81 | swimming_pool | — | 14,86 | Piscina pequeña; probablemente privada. |
| 16 | `way/1362027509` | CU | 106,62 | swimming_pool | — | 30,35 | Piscina; verificar propiedad. |
| 17 | `way/1362027510` | CU | 127,60 | swimming_pool | — | 56,34 | Piscina; verificar propiedad. |
| 18 | `way/1362027511` | CU | 111,70 | swimming_pool | — | 10,51 | Piscina; verificar propiedad. |
| 19 | `way/1362027512` | CU | 99,97 | swimming_pool | — | 31,33 | Piscina; verificar propiedad. |
| 20 | `way/1363832285` | CU | 30,44 | swimming_pool | — | 35,30 | Muy cerca del límite; verificar si está dentro. |
| 21 | `way/403957510` | CU | 65,86 | pitch | soccer | 519,73 | Cancha vecina; verificar. |
| 22 | `way/403957511` | CU | 36,96 | pitch | soccer | 478,17 | Cancha vecina; verificar. |
| 23 | `way/403957514` | CU | 69,42 | pitch | soccer | 675,32 | Cancha vecina; verificar. |
| 24 | `way/1371898120` | VALLECITO | 125,71 | pitch | soccer | 7 265,57 | Verificar si pertenece a El Vallecito. |
| 25 | `way/1371898121` | VALLECITO | 116,00 | pitch | multi | 557,30 | Verificar. |
| 26 | `way/1371898122` | VALLECITO | 99,45 | pitch | multi | 539,08 | Verificar. |

> Si una instalación está claramente fuera del cerco UAGRM o es de un tercero, **no la mapees como UAGRM**: déjala sin código o márcala para descartar.

## 2. Qué mapear además de los 26 candidatos

Los 26 candidatos cubren sobre todo la capa **`area`** (canchas, pistas, piscinas). Para completar las 4 capas, mapea solo lo que puedas ver y sustentar:

- **`edificio`:** coliseos, gimnasios y centros deportivos techados. No hay lista previa; usa nombre descriptivo si no conoces el oficial.
- **`punto_interes`:** entradas, rejas, rampas, sanitarios, bebederos. Si no se ve la huella, déjalo vacío.
- **`via`:** senderos y accesos con ancho real (ambos bordes), no una línea central.
- **`area`:** cualquier cancha/pista/piscina real que no esté en la lista OSM.

No inventes nombres oficiales ni códigos de facultad. Si no sabes el nombre, usa algo descriptivo y anótalo en `nota`.

## 3. Cómo dibujar en Google Earth Pro

1. Abre **Google Earth Pro** (escritorio). La versión web no exporta KML con la misma facilidad.
2. Busca el predio y acerca la imagen. Usa el reloj (`Imágenes históricas`) para elegir la imagen más clara y anota la fecha si la ves.
3. Crea una carpeta por capa: `areas`, `edificios`, `puntos`, `vias`.
4. Dentro de la carpeta, `Añadir` → `Polígono`.
5. Dibuja el **perímetro real**:
   - cancha/área: borde de la superficie deportiva o del cerco, según lo que quieras representar;
   - edificio: huella del techo;
   - acceso/punto: huella de la puerta, reja o rampa;
   - vía/sendero: ambos bordes del ancho real.
6. Cierra el polígono y ponle un **Nombre** con el código:
   - `CU-CANCHA01`, `CAMPUS-CANCHA01`, `VALLECITO-CANCHA01`
   - edificio: `CU-COL01`
   - punto: `CU-ENT01`
   - vía: `CU-V001`
7. En **Descripción**, escribe pares `clave=valor` separados por `;`:
   ```text
   nombre=Cancha de fútbol 1; entity_type=area; tipo=CANCHA_FUTBOL; sede=CU; material=cesped_sintetico; acceso=publico; fuente=google_earth_satelite; nota=perímetro digitalizado sobre imagen; osm_origin=way/250692718; grupo_id=18
   ```
8. Si una instalación tiene varias partes separadas, usa el mismo código con sufijo:
   - `CU-CANCHA01__1`, `CU-CANCHA01__2`
   - Yo las uno en un solo `MultiPolygon`.
9. No dibujes una sola caja de 4 esquinas si el borde es irregular. Traza el contorno real.
10. No marques `confirmado` en la Descripción. Todo entra como `pendiente` hasta tener evidencia.

## 4. Cómo exportar y entregar

1. En Google Earth Pro: `Archivo` → `Guardar` → `Guardar lugar como…`.
2. Formato: **KML** (no KMZ) para facilitar la revisión. Si solo tienes KMZ, también sirve.
3. Guarda un archivo por capa:
   ```text
   areas.kml
   edificios.kml
   puntos.kml
   vias.kml
   ```
4. Copia los archivos a esta carpeta del proyecto:
   ```text
   C:\University\SIG\SIG-Campos-Deportivos\GIS\data\incoming\google_earth\
   ```
5. Agrega un `atributos.csv` (opcional pero recomendado) con una fila por código. Puedes partir de:
   ```text
   GIS/data/review/plantilla_digitalizacion_grupo18.csv
   ```
   Columnas mínimas: `codigo, entity_type, tipo, sede, nombre, material, acceso, nota, osm_origin, fuente, grupo_id`.
6. Si no puedes dejar los archivos en esa carpeta, comprime todo en un `.zip` y compártelo; también puedo leerlo si queda dentro del proyecto.

## 5. Qué haré con lo que entregues

1. Leer el KML/KMZ y convertirlo a GeoJSON `EPSG:4326`.
2. Verificar anillos cerrados, autointersecciones, geometrías vacías y duplicados de `codigo`.
3. Unir las partes `__1`, `__2` en un `MultiPolygon`.
4. Incorporar los registros como `pendiente` con `review.py import-geojson`.
5. Ejecutar `classify → transform → import_data` en dry-run.
6. Devolverte un reporte de errores y una vista previa; no publicar ni confirmar nada sin evidencia.

## 6. Reglas de oro

- No inventar geometrías, nombres oficiales, superficies, capacidades ni accesos.
- No convertir puntos o líneas OSM en polígonos con buffers.
- No usar una imagen satelital como prueba de propiedad.
- Un `codigo` = una instalación. Si hay varias partes, usa sufijos y se unen.
- Si no sabes qué es, no lo mapees: es mejor una capa vacía que un dato falso.

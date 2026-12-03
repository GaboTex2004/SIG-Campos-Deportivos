# Auditoría de posibles duplicaciones y relaciones geométricas (GIS — Grupo 18)

Fecha de ejecución: 2026-12-02 · Herramientas: Shapely `2.0.6` y PyProj `3.7.0` (`EPSG:32720`, WGS 84 / UTM zona 20S).  
Fuente base: `GIS/data/raw/campos_deportivos_osm_raw.geojson` (`SHA-256: c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`) y límites candidatos `GIS/data/raw/boundaries/limites_universitarios_osm_raw.geojson` (`SHA-256: f2ebf9652740a3056a43c09f4638ff8158bfc710b54d58ad09a2f871f015dcb7`).

> **Regla metodológica:** No se eliminó ni combinó automáticamente ningún registro. Se conservan todos los identificadores OSM originales para decisión humana con evidencia en `GIS/data/review/review_manifest.json`.

---

## 1. Caso prioritario: `way/1210825968` vs. `way/1210825969`

Ambos polígonos presentan exactamente la misma superficie preliminar redondeada (`1175.94 m²`) y los mismos atributos OSM (`leisure=pitch`, `sport=basketball`, `layer=1`).

| Indicador geométrico (`EPSG:32720` / `EPSG:4326`) | Resultado real |
|---|---|
| Igualdad exacta (`equals_exact`, tol. `1e-7`) | `false` |
| Igualdad topológica (`equals`) | `false` |
| Superficie preliminar `way/1210825968` | `1175.94 m²` |
| Superficie preliminar `way/1210825969` | `1175.94 m²` |
| Centroide `way/1210825968` (lon, lat) | `(-63.1973680, -17.7763874)` |
| Centroide `way/1210825969` (lon, lat) | `(-63.1973921, -17.7767042)` |
| Distancia mínima borde a borde | `9.61 m` |
| Distancia entre centroides | `35.14 m` |
| Área de intersección | `0.00 m²` |
| Porcentaje de solapamiento | `0.00 %` |

**Conclusión técnica:** **Son dos geometrías distintas, paralelas y contiguas — NO son duplicadas ni superpuestas.** Comparten exactamente las mismas dimensiones rectangulares (probablemente digitalizadas copiando/desplazando una cancha junto a otra en OSM). **Acción:** Conservar ambos identificadores OSM por separado y verificar en campo si corresponden a dos canchas de básquet independientes y confirmar el significado de `layer=1` (nivel elevado o estructura).

---

## 2. Caso prioritario: `node/4062511758` (*Estadio Universitario*) vs. polígonos existentes

- **Elemento puntual:** `node/4062511758` (`Point`, coordenadas `[-63.1983508, -17.773989]`, `leisure=stadium`, `name=Estadio Universitario`, `operator=UAGRM`, `university=yes`, `sport=multi`, `source=survey`). **Sin superficie preliminar (`null`)** por tratarse de un punto.
- **Cruce espacial con todos los polígonos deportivos (< 100 m):**
  - **Único polígono coincidente:** `way/250692718` (`Polygon`, superficie preliminar **`7122.07 m²`**, `leisure=pitch`, `sport=soccer`, `surface=grass`, dentro de `Ciudadela Universitaria UAGRM`).
  - Relación topológica: `way/250692718` **cubre exactamente (`covers=true`, `distance_m=0.0 m`)** al punto `node/4062511758`.

**Conclusión técnica:** Existe una relación espacial directa entre el punto nominal *Estadio Universitario* (`node/4062511758`) y la cancha de fútbol de césped (`way/250692718`, `7122.07 m²`). **Acción:** No eliminar ni fusionar automáticamente. En la verificación de campo:
- Si ambos representan la misma entidad (cancha principal del Estadio Universitario), registrar el polígono verificado conservando ambos identificadores (`way/250692718` y `node/4062511758`) en el manifiesto de procedencia.
- Si el estadio comprende graderías/pista adicionales fuera de la cancha de césped, digitalizar el perímetro real del complejo o mantener la cancha y el complejo diferenciados según el esquema propio.

---

## 3. Caso prioritario: `way/310141580` (*Cancha Municipal*)

- **Ubicación espacial:** `contenido` (`0.0 m`) dentro del límite candidato OSM `way/165843591` (*Campus Universitario Universidad Autónoma Gabriel René Moreno*).
- **Superficie preliminar (`EPSG:32720`):** `1554.19 m²`.
- **Atributos OSM literales:** `name=Cancha Municipal`, `leisure=sports_centre`, `sport=soccer;basketball;volleyball`, `building=unknown`, `operator=gobierno`, `operator:type=government`.

**Conclusión técnica:**
1. **Pertenencia UAGRM no demostrada:** Pese a quedar dentro del polígono candidato OSM del Campus, sus etiquetas OSM señalan explícitamente operador gubernamental (`operator=gobierno`, `name=Cancha Municipal`). No se confirma como instalación universitaria sin respaldo institucional o verificación en campo.
2. **Clasificación de entidad corregida:** `leisure=sports_centre` con `building=unknown` **no** debe clasificarse automáticamente como `edificio` techado sin evidencia física de cubierta/estructura. Se mantiene como candidato pendiente de revisión.

---

## 4. Solapamientos y alertas adicionales en los 21 candidatos originales

- **Solapamientos polígono-polígono:** `0` pares superpuestos (`0.00 m²` de intersección entre todos los polígonos candidatos).
- **Polígonos adyacentes sin solapamiento (< 5 m):**
  - `way/250729700` (`1004.02 m²`) y `way/1210826005` (`475.66 m²`): distancia `2.65 m`, `0.0 %` solapamiento (canchas vecinas distintas).
  - `way/403957510` (`519.73 m²`), `way/403957511` (`478.17 m²`) y `way/403957514` (`675.32 m²`): distancias `1.66–1.89 m`, `0.0 %` solapamiento (complejo de canchas de fútbol sintético fuera de CU, `36.96–69.42 m` al exterior — revisar si son privadas comerciales).
- **Candidatos con indicios de acceso comercial o uso residencial privado:**
  - `way/310183794` (`5939.85 m²`, `access=customers`) y `way/315893186` (`1892.64 m²`, `access=customers`): requieren verificación de pertenencia/administración UAGRM.
  - 6 polígonos `leisure=swimming_pool` (`way/1361963593`, `way/1362027509`, `way/1362027510`, `way/1362027511`, `way/1362027512`, `way/1363832285`) con superficies entre `10.51 m²` y `56.34 m²`, ubicados entre `30.44 m` y `142.81 m` fuera de Ciudadela Universitaria: dimensiones compatibles con piscinas residenciales privadas; revisar y descartar con registro formal en `review_manifest.json` si se confirma que son ajenas a la UAGRM.

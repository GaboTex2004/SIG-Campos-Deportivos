# Guía paso a paso: Uso e interoperabilidad con ArcMap 10.8 y ArcGIS Pro

**Proyecto:** SIG Deportivo UAGRM — Grupo 18 (INF442-SA)  
**Fuente canónica única:** `GIS/data/canonical/` (compartida por la aplicación web y los paquetes ArcGIS)  
**Sistema de intercambio:** WGS 84 (`EPSG:4326`) · **Proyección métrica recomendada para layout:** UTM Zona 20S (`EPSG:32720`)

---

## 1. Paquetes disponibles y diferencia entre preliminar y definitivo

| Carpeta / Archivo | Estado | Contenido | Uso permitido |
|---|---|---|---|
| `GIS/cartography/preliminar/paquete_arcgis_preliminar_uagrm_g18.zip` | **PRELIMINAR** (`0` confirmadas) | `areas_preliminar.shp` (28), `edificios_preliminar.shp` (2), `limites_universitarios_ref.shp` (3, `OFICIAL=N`), CSV, GeoJSON, trazabilidad | Revisión académica, clasificación, edición de atributos y borradores de plano en ArcGIS |
| `GIS/cartography/preliminar/paquete_arcgis_osm_only_preliminar_uagrm_g18.zip` | **PRELIMINAR (100% OSM ODbL)** | `areas_osm_only_preliminar.shp` (25), `limites_universitarios_ref.shp` (3), CSV, GeoJSON | Alternativa libre de trazados Google Earth Pro si el docente exige únicamente datos OSM |
| `GIS/cartography/tabla_campos_deportivos/campos_deportivos_combinados_arcgis.zip` | **PRELIMINAR** | Vista unificada de los 30 polígonos con `CAPA`, `FUENTE`, `OSM_ID`, `ESTADO` | Consulta rápida conjunta en ArcGIS o en el visor web |
| `GIS/data/review/access_paths/candidatos_accesos_osm_work.shp` y `candidatos_senderos_osm_work.shp` | **PRELIMINAR (OSM Overpass)** | `32` puntos candidatos de acceso (`Point`) y `399` tramos de senderos/vías (`LineString`, `LONG_M` geodésica) | Selección y verificación de accesos/senderos deportivos reales en ArcMap/QGIS (no publicar sin verificar) |
| `GIS/cartography/exports/paquete_arcgis_definitivo_uagrm_g18.zip` | **DEFINITIVO** *(pendiente evidencia)* | `areas.shp`, `edificios.shp`, `puntos_interes.shp`, `vias.shp`, `limites_universitarios.shp` + CSV + GeoJSON + `export_provenance.json` | Entrega cartográfica oficial (generado únicamente por `export_data.py --with-zip` cuando existan registros confirmados con evidencia) |

> **Verificación local con ArcGIS Desktop 10.8 (`ArcPy`):** los 7 Shapefiles preliminares y de trabajo fueron abiertos e inspeccionados directamente con `ArcPy` (`ArcInfo 10.8`, `CheckGeometry_management`): todos reportan `GCS_WGS_1984 (EPSG:4326)`, UTF-8 intacto y **`0` errores geométricos**. El plano cartográfico final en PDF todavía debe maquetarse manualmente en Layout View una vez confirmados los datos.

> También puedes descargar el paquete `.zip` directamente desde la aplicación web con el botón **Descargar paquete ArcGIS (.zip)**, que distribuye exactamente el archivo generado por el pipeline Python/GeoPandas.

### Regenerar todas las capas desde un único comando Docker

```powershell
# Desde Proyecto/
docker compose run --rm gis python scripts/sync_canonical.py
```

Este comando único actualiza simultáneamente:
1. La fuente canónica (`GIS/data/canonical/`) que lee la aplicación web.
2. Los Shapefiles, CSV, GeoJSON y ZIP en `GIS/cartography/preliminar/` y `GIS/cartography/tabla_campos_deportivos/`.
3. La copia sincronizada en `Frontend/public/data/campos_deportivos_combinados.geojson`.
4. La verificación automática con GeoPandas y el informe `Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`.

---

## 2. Cómo abrir los archivos en ArcMap 10.8

1. **Descomprimir el `.zip`** en una carpeta local sin caracteres especiales problemáticos (por ejemplo `D:\SIG_UAGRM\paquete_arcgis\`). Verificar que cada capa conserve sus 5 componentes obligatorios: `.shp`, `.shx`, `.dbf`, `.prj` y `.cpg`.
2. Abrir **ArcMap 10.8** → crear un documento nuevo (`Blank Map`).
3. **Configurar el sistema de coordenadas del Data Frame** (recomendado para medir y diseñar escala métrica sin alterar los Shapefiles fuente en `EPSG:4326`):
   - Clic derecho sobre `Layers` en la Tabla de Contenidos → `Properties` → pestaña `Coordinate System`.
   - Elegir `Projected Coordinate Systems → UTM → WGS 1984 → Southern Hemisphere → WGS 1984 UTM Zone 20S (EPSG:32720)` → `Aceptar`.
4. **Cargar las capas por orden visual (de arriba hacia abajo):**
   - Clic en `Add Data (+)` y seleccionar:
     1. `puntos_interes.shp` *(cuando existan accesos confirmados — geometría `Point`)*
     2. `vias.shp` *(cuando existan senderos confirmados — geometría `LineString`)*
     3. `edificios_preliminar.shp` *(o `edificios.shp` en entrega final — `MultiPolygon`)*
     4. `areas_preliminar.shp` *(o `areas.shp` en entrega final — `MultiPolygon`)*
     5. `limites_universitarios_ref.shp` *(o `limites_universitarios.shp` — `MultiPolygon`)*
   - Opcional: agregar mapa base `Add Data → Add Basemap → OpenStreetMap` para contexto urbano.
5. Hacer clic derecho en `limites_universitarios_ref` → `Zoom To Layer` (o usar una consulta de definición `SEDE = 'CU'` para enfocarse en Ciudadela Universitaria).

---

## 3. Cómo abrir los archivos en ArcGIS Pro

1. Descomprimir el `.zip` con los 5 archivos (`.shp`, `.shx`, `.dbf`, `.prj`, `.cpg`).
2. Crear o abrir un proyecto (`Map`) en **ArcGIS Pro**.
3. En la pestaña `Map` → `Add Data` → agregar `areas_preliminar.shp`, `edificios_preliminar.shp` y `limites_universitarios_ref.shp` (y `puntos_interes.shp` / `vias.shp` cuando existan).
4. **Proyectar el mapa para layout métrico:** en el panel `Contents`, clic derecho en `Map → Properties → Coordinate Systems` → buscar `32720` (`WGS 1984 UTM Zone 20S`) → `OK`.
5. **Verificar codificación UTF-8:** el archivo `.cpg` (`UTF-8`) asegura que tildes y eñes (`Fútbol`, `Básquet`, `Césped sintético`) se muestren correctamente sin configuración extra.

---

## 4. Consultar la tabla de atributos y filtrar instalaciones

1. Clic derecho sobre la capa (`areas_preliminar` o `edificios_preliminar`) → `Open Attribute Table` (`Attribute Table` en ArcGIS Pro).
2. **Campos canónicos (idénticos a la aplicación web, nombres DBF ≤ 10 caracteres):**
   - `CODIGO`: identificador estable único (`CU-ESTADIO01`, `CAMPUS-CANCHA01`, `VAL-CANCHA01`, etc.).
   - `NOMBRE`: denominación de la instalación.
   - `TIPO`: código de clasificación (`CANCHA_FUTBOL`, `CANCHA_MULTIPLE`, `ESTADIO`, `CENTRO_DEPORTIVO`, `ESTACION_FITNESS`, `PISCINA`, etc.).
   - `DEPORTE`: deportes practicados en español.
   - `MATERIAL`: superficie física (si se conoce).
   - `SEDE` y `SEDE_NOM`: código (`CU`, `CAMPUS`, `VALLECITO`) y nombre completo de la sede.
   - `AREA_M2`: superficie geodésica en `m²` (`WGS84 Geod`, idéntica a la web y a PostGIS `ST_Area(geom::geography)`).
   - `FUENTE`: origen de la geometría (`DIG_MANUAL` o `OSM_ODBL`).
   - `OSM_ID`: identificador(es) OpenStreetMap asociados para trazabilidad.
   - `ESTADO`: `pendiente` o `confirmado`.
   - `REL_ESP`: relación espacial (`digitalizado`, `contenido`, `cercano`).
   - En límites: `OFICIAL` (`N` = referencial OSM, `S` = límite institucional verificado).
3. **Filtrar por sede o estado (Definition Query):**
   - ArcMap: `Properties → Definition Query → Query Builder` → ej. `"SEDE" = 'CU'` o `"ESTADO" = 'confirmado'`.
   - ArcGIS Pro: `Layer Properties → Definition Query → New definition query` → `SEDE is equal to CU`.

---

## 5. Aplicar simbología y clasificar instalaciones

1. **Áreas deportivas (`areas_preliminar.shp` / `areas.shp`):**
   - Abrir `Properties → Symbology → Categories → Unique Values` (ArcMap) o `Symbology → Unique Values` (ArcGIS Pro).
   - Campo de clasificación: `TIPO` (o `DEPORTE` para mapa temático por disciplina):
     - `CANCHA_FUTBOL` / `CANCHA_MULTIPLE` / `ESTADIO` / `CENTRO_DEPORTIVO` / `ESTACION_FITNESS`: relleno `#1A7F37` (transparencia 35–45%), borde `#14532D` (1.2 pt).
     - `PISCINA`: relleno `#0E7490` (transparencia 35%), borde `#155E75`.
     - `PISTA_ATLETISMO`: relleno `#B45309` (transparencia 35%), borde `#78350F`.
   - Para distinguir origen en borradores preliminares: clasificar por `FUENTE` (`DIG_MANUAL` en `#C2410C` vs. `OSM_ODBL` en `#D97706`).
2. **Edificios deportivos (`edificios_preliminar.shp` / `edificios.shp`):**
   - Símbolo único: relleno `#1D4ED8` (transparencia 30%), borde `#1E3A8A` (1.5 pt).
3. **Límites universitarios (`limites_universitarios_ref.shp`):**
   - Relleno transparente (`No Color`), borde discontinuo `#6D28D9` (2 pt). Rotular en leyenda explícitamente como *Límite universitario referencial (OSM — no oficial)* mientras `OFICIAL = 'N'`.
4. **Accesos (`puntos_interes.shp`, `Point`) y senderos (`vias.shp`, `LineString`):**
   - Cuando existan datos confirmados: marcadores puntuales (`#24292F` acceso, `#0969DA` servicio, `#D1242F` seguridad) y líneas (`#A0522D` peatonal discontinua, `#444C56` vehicular continua). Nunca convertirlos en polígonos.
5. **Etiquetado legible:** activar `Labels` usando `CODIGO` (o `[CODIGO] + vbNewLine + [NOMBRE]` en escala de detalle `1:2 500`–`1:5 000`) con halo blanco de 1 pt para no ocultar el mapa base.

---

## 6. Preparación del plano cartográfico final

Seguir el checklist completo de `GIS/cartography/GUIA_PLANO_FINAL.md` en **Layout View** (ArcMap) o **Insert → New Layout** (ArcGIS Pro), asegurando los **10 elementos obligatorios**:
1. Título institucional.
2. Mapa principal con capas verificadas y encuadre por sede (`CU` / `CAMPUS` / detalle).
3. Leyenda coherente con el esquema propio.
4. Barra de escala gráfica (metros) y escala numérica.
5. Flecha de norte.
6. Sistema de coordenadas (`WGS 84 EPSG:4326` en datos fuente / `UTM Zona 20S EPSG:32720` en layout).
7. Fuente de datos y atribución OpenStreetMap (ODbL).
8. Tabla de infraestructura vinculada por `CODIGO` (desde `areas.csv` / `edificios.csv`).
9. Identificación: *Universidad Autónoma Gabriel René Moreno · INF442-SA · Grupo 18 (Campos Deportivos)*.
10. Fecha real de elaboración.

Exportar el plano final a PDF (`300 dpi`) y PNG de respaldo.

---

## 7. Procedimiento controlado para importar correcciones hechas en ArcGIS

Si editas atributos o corriges vértices de un polígono en ArcMap 10.8 o ArcGIS Pro, **NO sobrescribas** los archivos de `GIS/data/raw/` ni modifiques la base de datos manualmente. Sigue este flujo controlado:

1. Guarda la capa corregida como Shapefile completo (`.shp/.shx/.dbf/.prj/.cpg`) o `.zip` dentro de `GIS/data/incoming/arcgis_edits/` (conservando la columna `CODIGO` y el `.prj`).
2. **Ejecuta primero en modo `dry-run` (por defecto, no modifica ningún archivo):**
   ```powershell
   docker compose run --rm gis python scripts/review.py import-arcgis `
     --input data/incoming/arcgis_edits/areas_corregidas.shp `
     --entity-type area --reviewer g18-arcgis
   ```
   - Verifica en el JSON de salida: `error_count == 0`, reproyección automática a `EPSG:4326` (si se guardó en `EPSG:32720`), cambios detectados por `CODIGO` y que ningún registro se auto-confirma sin `EVIDENCIA` + `VERIFICADO`.
3. **Aplica los cambios validados a `review_manifest.json`:**
   ```powershell
   docker compose run --rm gis python scripts/review.py import-arcgis `
     --input data/incoming/arcgis_edits/areas_corregidas.shp `
     --entity-type area --reviewer g18-arcgis --apply
   ```
4. **Regenera el pipeline canónico y verifica consistencia Web vs. ArcGIS:**
   ```powershell
   docker compose run --rm gis python scripts/classify.py
   docker compose run --rm gis python scripts/transform.py
   docker compose run --rm gis python scripts/sync_canonical.py
   ```
   - Esto deja sincronizados en un solo paso la aplicación web, los Shapefiles de ArcGIS y `Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`, sin ejecutar ninguna escritura remota en Supabase.

# Guía de Demostración y Defensa — SIG Deportivo UAGRM (Grupo 18 · INF442-SA)

Guion práctico de **10–12 minutos** sustentado exclusivamente en la implementación real y verificada del proyecto.

---

## 1. Preparación previa (2 minutos antes de exponer)

```powershell
Set-Location "D:\Universidad\SIG\Proyect SIG\SIG-Campos-Deportivos\Proyecto"
$env:APP_ENV="development"
$env:DATA_SOURCE="geojson"
docker compose up -d
docker compose ps
```
Confirmar abiertos:
1. Navegador en `http://localhost:5173` (vista inicial en OpenStreetMap).
2. `http://localhost:8000/docs` (Swagger FastAPI de solo lectura) y `http://localhost:8000/api/health/db`.
3. ArcMap 10.8 con el paquete abierto desde `GIS/cartography/preliminar/` (o `GIS/cartography/exports/` si ya fue confirmada la entrega definitiva).

---

## 2. Guion ordenado de la demostración (13 pasos)

1. **Presentación del problema:** falta de un inventario espacial unificado, verificable e interoperable de campos deportivos, coliseos, accesos y senderos de la UAGRM (Campus, Ciudad Universitaria y El Vallecito) entre la web y ArcGIS.
2. **Datos obtenidos de OpenStreetMap (OSM):** mostrar que partimos de extracciones raw inmutables verificadas con SHA-256 (`515` elementos principales + `19` de El Vallecito = `534` deportivos deduplicados, `3` límites referenciales y `450` elementos de accesos/senderos acotados vía Overpass), aplicando selección espacial a `≤ 150 m` (`26` candidatos deportivos) sin asumir pertenencia solo por cercanía.
3. **Digitalización manual:** explicar los `15` levantamientos de Campus/CU (`13` áreas + `2` edificios) preservados con su propia procedencia (`digitalizacion_manual`) separados de OSM, documentando la evaluación de licencias de Google Earth Pro vs. OpenStreetMap ODbL (`Docs/MATRIZ_REVISION_GEOGRAFICA.md`).
4. **Reconciliación de geometrías:** mostrar el filtro **Fuente / Vista** en la web (`Conciliado 30` vs `Solo OSM 26` vs `Digitalización 15` vs `Todos 41`). Demostrar el caso del **Estadio Universitario (`CU-ESTADIO01`)**: 3 registros de origen (`survey/CU-ESTADIO01`, `way/250692718`, `node/4062511758`) consolidados en una sola instalación sin duplicar superficie (`8 922.33 m²`).
5. **Visualización del mapa:** mostrar el mapa interactivo Leaflet a pantalla completa con diseño oscuro Liquid Glass; alternar en `MapControls` entre **OpenStreetMap** (predeterminado, compatible con todos los grupos, sin etiquetas Esri) y **Esri Dark Gray** (alternativa oscura), demostrando que las coordenadas y atributos vectoriales no cambian al cambiar el mapa base.
6. **Filtros por sede y deporte:** seleccionar `CU` (solo límite CU + 21 instalaciones), `CAMPUS` (4), `VALLECITO` (5) y `Ver todas`; filtrar `Fútbol`, `Fútbol de salón` y `Básquet`; mostrar una combinación sin resultados (ej. `VALLECITO` + `Básquet`) comprobando el aviso claro sin borrar filtros ni desplazar el mapa fuera de la sede.
7. **Consulta de una instalación:** hacer clic en `CU-ESTADIO01` o `CU-POLI01` (en el mapa o en la tabla inferior `AttributesSheet`) para abrir la ficha flotante con código canónico, procedencia, referencias OSM auditables (sin URLs falsas para `survey/...`), estado de verificación y criterios de conciliación.
8. **Superficie y atributos:** señalar en la ficha y tabla las superficies reales calculadas con geodésica **`WGS84 Geod`** (idéntica a PostGIS `ST_Area(geom::geography)`), nunca a partir de grados ni inventadas sobre geometrías `Point` o `LineString`.
9. **Importación Shapefile en navegador:** abrir `AttributesSheet` → pestaña **Datos locales** y cargar la tabla preliminar (o un `.zip`/`.shp + .dbf + .prj` de ArcGIS). Resaltar el aviso de que es una capa temporal independiente de filtros que no modifica la base de datos.
10. **Edición de atributos:** activar **Editar tabla**, modificar un atributo (o agregar una columna temporal), activar **Etiquetas** y descargar **CSV**, **GeoJSON** y **Shapefile (.zip)**. Mostrar cómo `review.py import-arcgis` permite reimportar correcciones hechas en ArcMap al manifiesto controlado (dry-run por defecto, sin auto-confirmar).
11. **Exportación ArcGIS unificada:** pulsar **"Descargar paquete ArcGIS (.zip)"** (servido por FastAPI desde Python/GeoPandas con etiqueta explícita `Preliminar` o `Definitivo`). Explicar la paridad verificada en vivo (`Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md`: `30/30` códigos, `3/3` límites, `0` discrepancias) y el bloqueo automático de ZIPs definitivos obsoletos.
12. **Base de datos PostGIS y seguridad RLS:** mostrar `Database/migrations/001..003*.sql`, explicar el modelo mixto (`MultiPolygon`/`Point`/`LineString`), los índices GiST, las políticas RLS que ocultan pendientes y `carga` al rol de solo lectura (`sig_g18_readonly`), y el rol `sig_g18_importer` **sin `BYPASSRLS`** acotado estrictamente a `grupo_id = 18`, ya validado en PostGIS 17 local aislado.
13. **Plano cartográfico:** mostrar las capas separadas (`areas`, `edificios`, `limites_universitarios_ref`, y candidatos de `accesos`/`senderos`) abiertas en ArcMap 10.8 con Data Frame en `EPSG:32720` (UTM 20S), simbología diferenciada, tabla de atributos vinculada por `CODIGO` y los 10 elementos obligatorios del plano (`Docs/GUIA_ARCGIS_ARCMAP_PRO.md`).

---

## 3. Conceptos clave para responder con precisión

| Concepto | Definición práctica aplicada en este proyecto |
|---|---|
| **Mapa base (*Basemap*)** | Teselas raster de fondo solo para contexto visual (**OpenStreetMap** predeterminado o **Esri Dark Gray**). No contiene ni altera los datos del inventario. |
| **Datos vectoriales** | Capas geográficas propias con geometrías exactas y atributos consultables/editables servidas desde la fuente canónica o PostGIS. |
| **`Point`** | Coordenada puntual `(lon, lat)` usada para **accesos y puntos de interés** (`punto_interes`); no tiene superficie (`area_m2 = NULL`). |
| **`LineString`** | Secuencia ordenada de vértices que representa un eje lineal para **senderos y vías** (`via`); se mide por longitud geodésica real (`longitud_m`), sin inventar buffers. |
| **`Polygon` / `MultiPolygon`** | Recintos cerrados (con soporte de anillos interiores/agujeros) usados para **campos deportivos (`area`)**, **edificios deportivos (`edificio`)** y **sedes (`sede`)**; promovidos consistentemente a `MultiPolygon` en el esquema propio. |
| **GeoJSON** | Formato estándar abierto JSON para intercambio web (`EPSG:4326`, orden `[longitud, latitud]`), consumido directamente por FastAPI y Leaflet. |
| **Shapefile** | Formato clásico de ArcGIS compuesto por 5 archivos inseparables: `.shp` (geometría), `.shx` (índice), `.dbf` (tabla de atributos, columnas ≤ 10 caracteres), `.prj` (CRS `EPSG:4326`) y `.cpg` (codificación `UTF-8`). |
| **`EPSG:4326`** | Sistema geográfico global **WGS 84** en grados decimales; usado como estándar único de almacenamiento e intercambio (PostGIS, GeoJSON, Shapefile). |
| **`EPSG:32720`** | Proyección métrica **WGS 84 / UTM Zona 20 Sur** correspondiente a Santa Cruz de la Sierra; usada para cálculos planares de referencia (`AREA_UTM20`), distancias espaciales y layout de impresión en ArcMap. |
| **PostgreSQL** | Sistema gestor de base de datos relacional (v17) que garantiza integridad referencial (FKs), transacciones ACID, roles y Row Level Security (RLS). |
| **PostGIS** | Extensión espacial de PostgreSQL que añade tipos `geometry`/`geography`, validación topológica (`ST_IsValid`), índices espaciales GiST y cálculos geodésicos (`ST_Area(geom::geography)`). |
| **ArcGIS (ArcMap 10.8 / Pro)** | Software SIG de escritorio donde se inspeccionan, editan, simbolizan y maquetan los mismos Shapefiles generados desde nuestra fuente canónica para emitir el plano cartográfico final. |

---

## 4. Posibles preguntas del ingeniero y respuestas sustentadas

1. **¿Por qué no muestran todavía instalaciones como "confirmadas" en Supabase?**
   - Por rigor metodológico y control de calidad: cercanía espacial en OSM o un trazado digitalizado sin acta/foto no prueba propiedad universitaria (por ejemplo, `CAMPUS-POLI01` tiene conflicto con OSM *Cancha Municipal*, `operator=gobierno`, y existen 6 piscinas externas probablemente residenciales). Tanto la BD (`CHECK (NOT verificado OR (evidencia IS NOT NULL AND verificado_en IS NOT NULL))`) como `export_data.py` e `import_data.py` bloquean por diseño publicar datos sin evidencia verificable.
2. **¿Cómo garantizan que la web y ArcGIS tienen exactamente los mismos datos?**
   - Ambos se alimentan de una única fuente canónica generada por `GIS/scripts/sync_canonical.py` en `GIS/data/canonical/`. Además, `verify_consistency.py` consulta en vivo el endpoint FastAPI y lo compara registro por registro contra los Shapefiles leídos con GeoPandas (`30/30` códigos y `3/3` límites con `0` discrepancias).
3. **¿Cómo evitan mezclar polígonos, puntos y líneas en un mismo Shapefile?**
   - El formato Shapefile admite un solo tipo geométrico por archivo. Por eso el esquema propio, el importador y el exportador separan explícitamente `areas` (`MultiPolygon`), `edificios` (`MultiPolygon`), `puntos_interes` (`Point`), `vias` (`LineString`) y `limites_universitarios` (`MultiPolygon`). Incluso el exportador temporal del navegador (`shapefileExport.ts`) separa automáticamente geometrías mixtas en archivos distintos dentro del ZIP.
4. **¿Por qué usan `WGS84 Geod` / `ST_Area(geom::geography)` en vez de calcular áreas en grados?**
   - Calcular áreas en grados (`EPSG:4326` planar) produce valores sin sentido físico. Usando `pyproj.Geod(ellps="WGS84")` en Python y `ST_Area(geom::geography)` en PostGIS obtenemos metros cuadrados exactos sobre el elipsoide WGS84 (y reportamos `AREA_UTM20` en `EPSG:32720` como referencia).
5. **¿Qué pasa si un estudiante edita atributos en la web? ¿Altera la base de datos?**
   - No. La API pública es estrictamente de solo lectura (`GET`), el rol web (`sig_g18_readonly`) tiene `default_transaction_read_only = on` y sin permisos de escritura, y la edición en *Datos locales* vive únicamente en memoria del navegador. Para llevar correcciones al repositorio se descarga el archivo y se valida mediante `review.py import-arcgis` o `review.py import-csv` (en dry-run primero).
6. **¿Cómo aseguran la seguridad en Supabase si varios grupos comparten el proyecto?**
   - Todas las 14 tablas tienen RLS activado, las 3 vistas usan `security_invoker = true`, `sig_g18_readonly`/`anon` no pueden ver instalaciones pendientes ni `carga`/`schema_version`, y `sig_g18_importer` opera **sin `BYPASSRLS`** bajo políticas RLS `USING (grupo_id = 18) WITH CHECK (grupo_id = 18)`, impidiéndole alterar registros de otros grupos (comprobado con pruebas reales en PostGIS 17).
7. **¿Por qué usan Leaflet + OpenStreetMap en vez de ArcGIS Maps SDK?**
   - Leaflet es ligero, abierto (BSD) y compatible con el stack acordado entre los grupos; OpenStreetMap es nuestro mapa base predeterminado por interoperabilidad y licencia abierta (con Esri Dark Gray disponible como vista alternativa), mientras la compatibilidad con ArcGIS se garantiza a nivel de datos mediante Shapefiles completos (`.shp/.shx/.dbf/.prj/.cpg`) y GeoJSON en `EPSG:4326`.
8. **¿Qué ocurre con la licencia de Google Earth Pro frente a OpenStreetMap?**
   - Documentamos en `Docs/MATRIZ_REVISION_GEOGRAFICA.md` que Google Earth Pro restringe la redistribución de vectores trazados sobre sus imágenes. Por ello mantenemos separada la variante **100% OpenStreetMap ODbL (`25` polígonos + accesos/senderos OSM)** para poder entregar un conjunto totalmente libre de conflictos de redistribución según lo que defina el docente.

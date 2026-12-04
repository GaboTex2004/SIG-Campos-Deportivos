# Resumen del proyecto — SIG Deportivo UAGRM (Grupo 18)

## ¿Qué problema resuelve?
Docentes, estudiantes y visitantes de la **Universidad Autónoma Gabriel René Moreno (UAGRM)** necesitan ubicar con precisión las canchas abiertas, coliseos, gimnasios, accesos y senderos deportivos en sus distintos recintos universitarios (Campus Universitario, Ciudadela Universitaria, El Vallecito y demás sedes). Actualmente esa información está dispersa y no existe un inventario georreferenciado unificado ni un plano temático actualizado.

## ¿Qué es un SIG?
Un **Sistema de Información Geográfica (SIG)** es un conjunto de datos georreferenciados, software y procedimientos que permite capturar, almacenar, validar, analizar y visualizar elementos del mundo real (polígonos de canchas, coliseos, accesos y senderos) vinculados a sus atributos técnicos (nombre, sede, deporte, material, superficie real en metros cuadrados). El esquema propio usa geometría real por capa: `MultiPolygon` en áreas/edificios, `Point` en puntos de interés y `LineString` en vías.

## ¿Qué estamos desarrollando?
Para la materia **Sistemas de Información Geográfica (INF442-SA, Grupo 18)** desarrollamos dos entregables integrados:
1. **Una aplicación web interactiva de consulta pública (solo lectura)** con mapa, búsqueda natural en español/inglés, filtros por sede/deporte/categoría/capa, tabla sincronizada, fichas de atributos y leyenda cartográfica.
2. **Un paquete cartográfico y de datos interoperables** (GeoJSON, CSV y Shapefiles en `EPSG:4326`) preparado según el modelo de datos común de los 22 grupos de la materia, listo para elaborar el plano definitivo en ArcMap/QGIS.

## Tecnologías utilizadas
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS 3 y Leaflet / React Leaflet (servido con Nginx).
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2 y psycopg 3 (API pública de solo lectura).
- **Módulo GIS (ETL independiente):** Python 3.12, GeoPandas, Shapely, PyProj y Pyogrio (ejecutado bajo demanda en Docker).
- **Base de datos definitiva:** Supabase Cloud (PostgreSQL 17 + PostGIS ya habilitado).
- **Despliegue reproducible:** Docker Compose (`frontend`, `backend` y perfil `tools` para `gis`).

## ¿Cómo conseguimos los datos geográficos?
1. **Base preliminar OpenStreetMap (ODbL):** Se extrajeron 515 elementos deportivos en el entorno central de Santa Cruz (`campos_deportivos_osm_raw.geojson`), 19 elementos adicionales en el entorno de El Vallecito (`campos_deportivos_vallecito_raw.geojson`) y 3 polígonos candidatos de límites universitarios (`way/165843591` Campus, `way/326801503` Ciudadela, `way/352339564` El Vallecito).
2. **Selección espacial reproducible:** Mediante `spatial_select.py` se redujo el universo de 534 elementos OSM a **26 candidatos espaciales** (`13 contenido` y `13 cercano` <= 150 m) con cálculo reproducible de superficies preliminares en `EPSG:32720`.
3. **Verificación de campo y digitalización manual (en curso):** Cada candidato requiere confirmación real con evidencia en `GIS/data/review/review_manifest.json` antes de considerarse dato oficial UAGRM.

## Diferencia entre candidatos y registros confirmados
- **Candidatos pendientes (ámbar discontinuo):** Objetos encontrados en OpenStreetMap dentro o cerca de los recintos universitarios. Pueden incluir instalaciones municipales o piscinas privadas vecinas. Solo se muestran en **modo de trabajo local (`DATA_SOURCE=geojson`)**, nunca en producción.
- **Registros confirmados (verde sólido / azul sólido):** Instalaciones cuya pertenencia a la UAGRM, geometría y atributos fueron verificados con evidencia documentada y fecha de verificación. Son los únicos datos elegibles para publicarse en la API definitiva (`DATA_SOURCE=postgis`), importarse a Supabase y exportarse al plano final.

## ¿Qué está operativo hoy?
- Aplicación web completa con Docker Compose (`localhost:5173`), búsqueda bilingüe con equivalencias deportivas, filtros facetados, 4 capas oficiales + capas de trabajo local, centrado por sede, tabla sincronizada y fichas con OSM ID, superficie preliminar y enlace a OpenStreetMap.
- Pipeline GIS validado con Shapely/GeoPandas/PyProj (`validate`, `spatial_select`, `review`, `classify`, `transform`, `import_data` dry-run y `export_data` para las 4 capas en GeoJSON/CSV/Shapefile).
- Conexión TLS a Supabase verificada con PostGIS habilitado.
- Suites de pruebas automatizadas pasando en Backend, Frontend y GIS.

## Cómo ejecutar la aplicación
Ver instrucciones exactas paso a paso en `Docs/GUIA_COMPANEROS.md` o ejecutar `.\iniciar-local.ps1` desde la raíz del repositorio `Proyecto/`.

## ¿Qué queda pendiente para la entrega?
Ver el detalle priorizado en `Docs/ESPECIFICACIONES.md`: diseñar e instalar el esquema propio PostGIS, verificar en campo y digitalizar los campos deportivos UAGRM reales, habilitar/ejecutar la carga controlada, exportar los Shapefiles finales y armar el plano definitivo en ArcMap/QGIS.

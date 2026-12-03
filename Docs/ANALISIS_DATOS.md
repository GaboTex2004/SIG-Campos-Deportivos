# Análisis de datos OSM

Auditoría local, 2026-12-02. Archivo: `../GIS/data/raw/campos_deportivos_osm_raw.geojson` respecto a Proyecto (ruta real Proyecto/GIS/data/raw). Lectura mediante json de Python, sin modificar el original. No se realizaron llamadas Overpass ni se incorporaron datos externos.

## Inventario y procedencia

515 features: 507 Polygon, 7 Point y 1 LineString. Generador overpass-turbo, timestamp 2026-12-02T19:49:17Z, aviso ODbL presente. No hay CRS explícito en cabecera; coordenadas compatibles con lon/lat y convención GeoJSON, no prueba independiente del datum del levantamiento. Extensión observada: oeste -63.2049234, sur -17.7900838, este -63.1749797, norte -17.760101. Es un recorte, no evidencia de cobertura de toda Santa Cruz ni de todas las sedes UAGRM.

SHA-256 del original: `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`.

## Atributos presentes

Conteos de elementos que contienen cada clave (no implica verificación del valor):

| Atributo | Cantidad |
|---|---:|
| @id | 515 |
| leisure | 515 |
| sport | 132 |
| source | 98 |
| access | 61 |
| surface | 54 |
| location | 41 |
| name | 21 |
| building | 12 |
| addr:city | 8 |
| addr:street | 8 |
| lit | 7 |
| operator | 2 |
| layer | 2 |
| addr:country | 1 |
| operator:type | 1 |
| barrier | 1 |
| swimming_pool | 1 |
| university | 1 |
| fixme | 1 |
| addr:housenumber | 1 |
| internet_access | 1 |

No existen owner, códigos comunes, sede/unidad confirmadas, fecha de verificación universitaria, superficies calculadas ni evidencia documental de propiedad. Faltan name en 494, sport en 383, surface en 461 y access en 454. No convertir ausencias en afirmaciones: en particular el acceso público por defecto del esquema propio puede dar información falsa si se importa sin revisión.

## Categorías

| leisure | Cantidad |
|---|---:|
| swimming_pool | 364 |
| pitch | 126 |
| sports_centre | 21 |
| track | 2 |
| stadium | 1 |
| fitness_station | 1 |

| sport literal | Cantidad |
|---|---:|
| (ausente) | 383 |
| soccer | 35 |
| soccer;basketball | 30 |
| tennis | 28 |
| multi | 18 |
| padel | 8 |
| basketball | 5 |
| soccer;basketball;volleyball | 2 |
| racquet | 2 |
| running | 2 |
| soccer;basketball;multi | 1 |
| fitness | 1 |

Preservar el valor original de sport y separar valores múltiples solo en un campo derivado. swimming_pool no prueba uso deportivo universitario. Materiales presentes: clay 25, concrete 14, grass 8, artificial_turf 7; clay no tiene equivalencia inequívoca en el catálogo común: revisar, no sustituir automáticamente por tierra. Acceso: private 44, yes 9, customers 7, permissive 1; el contrato publico/restringido requiere reglas revisadas y conservar tag original.

## Geometrías y duplicación

Comprobaciones realizadas: JSON parseable, 507 anillos con al menos cuatro posiciones y cierre exacto; todas las posiciones recorridas finitas y dentro de rangos lon/lat. No hay ids repetidos ni geometrías exactamente idénticas al serializar su estructura. Estos controles no prueban validez OGC: faltan autointersecciones, degeneraciones, igualdad espacial con distinto orden de vértices y solapes. Shapely y GeoPandas no están instalados en el Python disponible; no se instalaron por restricción del usuario. Validez topológica global: PENDIENTE, no declarar 507 polígonos válidos.

Posible duplicado semántico: `way/397184414` y `node/1847356987`, ambos Club de Tenis Santa Cruz. Revisar nodo dentro del recinto y si representa entidad general versus parte; no eliminar automáticamente. También revisar solapes y relaciones complejo/cancha: contención no equivale a duplicidad.

La línea `way/1369762338` es leisure=track, sport=running. No es un polígono de cancha ni un sendero automáticamente. Los siete puntos no permiten calcular superficie; digitalizar contornos con evidencia antes de cargarlos en area. Promover Polygon a MultiPolygon conserva coordenadas; no reparar silenciosamente geometrías inválidas.

## Candidatos universitarios y pertenencia

Búsqueda literal en atributos de uagrm, univers y moreno: un resultado, `node/4062511758`, name=Estadio Universitario, operator=UAGRM, university=yes, source=survey, sport=multi. Es una pista explícita en OSM, no confirmación institucional ni verificación actual de campo. Es Point: no aporta huella ni superficie. No hay candidatos adicionales detectados por esta búsqueda; ello no demuestra que no existan otras instalaciones UAGRM.

## Procedimiento de selección y preparación

1. Mantener raw y hash; guardar consulta Overpass y fecha si se consiguen, porque la consulta original no está adjunta. Preservar feature.id, properties.@id, tags source, operador y timestamp del conjunto. Separar node/way/relation del número; un número sin tipo no es clave OSM suficiente.
2. Obtener límites oficiales o verificados de sedes, inventario deportivo y evidencia institucional/campo. La ausencia de esos insumos bloquea selección definitiva, no justifica inventar polígonos.
3. Generar candidatos por etiquetas y cruce espacial con límites. Registrar contiene/interseca/cercano para revisión, jamás como prueba automática de propiedad.
4. Revisar cada candidato: evidencia, responsable de revisión, fecha, estado confirmado/descartado/pendiente y motivo. Publicar como UAGRM solo confirmados; pendientes en capa de trabajo separada. Verificar también instalaciones fuera de las sedes centrales.
5. Digitalizar perímetros y accesos reales; mantener vínculo al objeto OSM aunque cambie la geometría derivada. Techados a edificio, canchas abiertas a area. Si un nodo representa un complejo con varias canchas, relación de procedencia uno-a-varios documentada, sin duplicar entidades.
6. Validar con Shapely is_valid/explain_validity o PostGIS ST_IsValidDetail en fase autorizada; revisar reparaciones y comparar original/derivado. Comprobar geometría no vacía, dimensión y SRID; separar rechazados con diagnóstico.
7. Revisar duplicados por tipo/id, igualdad topológica, proximidad, nombres y solapes. Conservar ambos ids en manifiesto cuando una entidad los reúna. No colapsar por nombre ni borrar canchas contenidas.
8. Clasificar con catálogos comunes y códigos acordados; calcular ST_Area(geom::geography) únicamente sobre polígonos confirmados y válidos. No buffers de puntos ni áreas por defecto. Registrar método y unidades. Verificar cálculo independiente en herramienta SIG.
9. Exportar GeoJSON y paquete común por códigos con campos/CRS de la plantilla; manifiesto separado conserva toda procedencia, evidencias y transformaciones. Mostrar atribución OpenStreetMap y conservar aviso ODbL del archivo.

## Criterios de salida

Cada registro entregado debe tener geometría válida, código común estable, grupo_id=18 cuando corresponda a nuestro aporte, relación de procedencia y evidencia de pertenencia. Conteos de aceptados, pendientes y descartados deben reconciliarse con los 515 originales, permitiendo relaciones documentadas uno-a-varios. No hay todavía un subconjunto universitario final ni superficies verificadas. Esta auditoría no generó datos ficticios ni alteró el original.

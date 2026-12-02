# Herramientas GIS
Ejecutar desde Proyecto con docker compose run --rm gis python scripts/<comando>.py. Servicio tools sin HTTP ni puertos. Python 3.12 y dependencias fijadas en requirements.txt.

Orden: validate → classify → transform → import_data (dry-run). export_data admite --format geojson/csv/shapefile para datos confirmados con evidencia. Todos aceptan las rutas predeterminadas dentro del contenedor; validate/import/export permiten --input.
Raw es inmutable. validate calcula hash, rango de coordenadas, cierre de anillos, validez Shapely, vacíos y duplicados OSM; devuelve código 1 ante inválidos. No repara geometrías.
classify conserva tags, separa candidatos nominales y genera manifiesto; no confirma ni descarta automáticamente. La revisión institucional debe documentar status, evidence y verified_at antes de exportar; aún no existe un importador de fichas de revisión.
transform conserva huecos al promover Polygon a MultiPolygon; no convierte puntos ni calcula superficies ficticias. Los tipos propuestos requieren revisión. No reproyecta CRS desconocidos silenciosamente.
import_data tiene dry-run y bloquea --execute antes de abrir conexión. El adaptador de escritura queda pendiente del SQL común: deberá usar engine.begin, rollback, FK resueltas por códigos y upsert por codigo, con procedencia atómica.
Resultados en data/processed, data/rejected y cartography/exports. El reporte actual tiene status=blocked porque no hay Shapely instalado; **no es una validación topológica aprobada**. Clasificación nominal sí ejecutada: 515 pendientes, 1 candidato, 0 confirmados.

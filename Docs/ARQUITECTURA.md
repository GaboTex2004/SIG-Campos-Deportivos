# Arquitectura aprobada e implementada en fuentes
Prevalece el encargo de implementación sobre la propuesta anterior.
Frontend React 18/TypeScript/Vite/Tailwind 3, Leaflet 1.9/React Leaflet 4 y Lucide, por features map/sports/search. Nginx sirve build y proxy /api; backend FastAPI único por módulos infrastructure/cartography/catalogs con core de configuración, sesiones y errores. GIS es CLI Python independiente con GeoPandas/Shapely/PyProj, no microservicio.
Compose: frontend y backend permanentes; gis bajo perfil tools. Supabase externo. No autenticación, rutas de escritura, reservas, colas ni base local.
Raw en GIS/data/raw; procesados y rechazados separados; datos pendientes jamás alimentan la UI pública.
La API inicia sin DATABASE_URL, diferencia salud HTTP y DB, utiliza TLS/pool pequeño/read-only/timeouts. Los routers de datos son contratos bloqueados hasta recibir SQL real: no se inventaron consultas a tablas.
El frontend consume /api/areas y comparte resultados filtrados entre GeoJSON Leaflet, tabla y ficha. No descompone anillos, soportando geometrías a través de Leaflet. Tiene estados de carga/error/configuración/ausencia de confirmados y filtros. Renderizado visual y build pendientes por dependencias inaccesibles.
No se crearon repository.py/schemas.py vacíos en módulos que todavía solo ofrecen contratos bloqueados. Importación real y SQL están deliberadamente deshabilitados.

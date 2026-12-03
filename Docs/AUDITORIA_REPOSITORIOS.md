# Auditoría de repositorios

Inspección estática del código local, 2026-12-02. No se instalaron dependencias, ejecutaron aplicaciones, pruebas de repositorios ni contenedores. Las versiones siguientes son restricciones declaradas, no versiones comprobadas en ejecución. Rutas relativas a Referencias/. No se modificó código de referencia.

## fastapi-with-postgis

Arquitectura separada: frontend/src con App.tsx, api.ts, constants.ts y components; backend/app con api, schemas, services, repositories, models, core; migrations Alembic, scripts y tests unit/integration. Organización clara por responsabilidades; tipado, configuración Ruff/mypy y pruebas presentes no equivalen a pruebas aprobadas.

`frontend/package.json`: React 18.3.1, React Leaflet 4.2.1, Leaflet 1.9.4, Vite 5.4.11, TypeScript 5.6.3, Tailwind 3.4.17 (rangos caret). `backend/pyproject.toml`: Python >=3.12, FastAPI >=0.115, SQLAlchemy >=2.0.36, GeoAlchemy2 >=0.16, psycopg >=3.2, Alembic >=1.14, Pydantic >=2.9, uvicorn >=0.32. Límites inferiores amplios requieren fijación reproducible en implementación.

Código comprobado: `backend/app/api/places.py` expone GET /places con bbox, radio, categoría, rating, precio, horario, orden y límite; valida parámetros y llama servicio. `repositories/place_repo.py` usa SQL parametrizado, ST_DWithin/ST_Distance con geography, ST_AsGeoJSON, bbox e índice; cambiar FROM places y atributos al modelo común. Solapamiento de bbox no equivale a contención exacta de polígonos. No confundir estos filtros con una búsqueda textual universitaria ya implementada.

`models/place.py`, `neighborhood.py`, `road.py` modelan puntos, POLYGON y LINESTRING; `core/db.py` usa create_engine, pool_pre_ping y sesiones por petición. Conexión PostgreSQL configurable permite adaptar a Supabase con TLS y rol restringido; no es integración Supabase Auth lista. Hay red/rutas y pruebas A*, pero su esquema vial no es via/via_nodo del documento común.

`components/MapView.tsx` representa CircleMarker, Polygon y Polyline, popups, radio y eventos del mapa. Solo lee coordinates[0] del polígono: pierde agujeros y no maneja MultiPolygon como necesita el proyecto. `FilterPanel.tsx` y `api.ts` son candidatos a adaptación; eliminar ratings, precios y ciudades ajenas. No se encontró Dockerfile/Compose en este repositorio.

Licencia MIT, copyright 2026 sany2k8 (`LICENSE`): conservar íntegramente aviso y licencia en derivados. Reutilización recomendada: estructura de sesiones, patrones de consulta parametrizada, mapa y filtros; no copiar seeds ni migraciones de places. Estimación: extracción/adaptación focalizada 4-7 h; adaptación integral 12-20 h y mayor riesgo de arrastrar dominio ajeno. Son estimaciones, no mediciones.

## maps

Aplicación JavaScript imperativa con Leaflet global, jQuery, Fuse, Webpack, assets GeoJSON/SVG por edificio/planta; src/views, components, utils, data, styles, lib; draw contiene utilidades Python, resources planos y helm despliegue adicional. No es React ni API de base de datos.

`package.json`: Webpack ^5.73.0, CLI ^4.10.0; jQuery vendorizado 3.6.0; bibliotecas en src/lib no gestionadas homogéneamente por npm. Script test devuelve error deliberado: no hay suite funcional configurada en ese script.

`src/utils/addData.js` carga JSON por AJAX, agrega Polygon con L.geoJSON y overlays SVG por piso. `views/featureDisplay.js` define estilos/filtros y popups. `components/autocompleteSearchBox.js` usa Fuse sobre properties.title; manipula HTML con atributos, por lo que conviene evitar interpolación de contenido no confiable. No se identificó una leyenda temática independiente equivalente a v_leyenda: implementarla.

`views/draw.js`: Leaflet.draw habilitado por ?draw=true, polígonos y marcadores; líneas desactivadas, eliminación desactivada; exporta datos de dibujo, no persiste en PostGIS. Usa prompts, campos provisionales y anillo que no cierra explícitamente al capturar coordenadas: no importar sin validación. Configuración y planos pertenecen a otras universidades, no son datos UAGRM.

`Dockerfile`: build node:16-alpine + npm ci + Webpack; sirve dist con nginx-unprivileged. Compose prod expone 8080. útil como patrón multietapa, requiere revisar imagen base y empaquetado. Supabase/PostGIS no están integrados: requeriría API nueva.

MIT, copyright 2022-present CentraleSupélec (`LICENSE.md`); `LICENSE.dependencies.md` contiene avisos adicionales, incluido Leaflet BSD y jQuery. Conservar atribuciones específicas de componentes derivados. `views/map.js` desactiva attributionControl: no trasladar esa configuración; mantener atribución OSM visible.

Compatibilidad conceptual buena para capas, plantas y popups; migración literal a React costosa. Reutilizar selectivamente estilos/comportamientos permitidos, preferir componente React nuevo para leyenda. Estimación 2-4 h por adaptación pequeña; 10-16 h para portar su interfaz completa.

## osm-pois-sport-facilities

Pipeline Python: src/core (extracción Overpass/osmium, configuración, procesamiento deportivo), src/utils (validación y rendimiento), INPUT/config.yaml, tests. `extract_pois_overpass.py` configura snapshot, timeout/cache y llama OSMnx features_from_place con reintentos y backoff. No se ejecutó extracción nueva.

requirements: GeoPandas >=0.14, OSMnx >=1.9, pandas >=2, PyYAML >=6, Shapely >=2, PyProj >=3.4, tqdm >=4.65, pyosmium >=3.7. `pyproject.toml` declara Python >=3.14 y dependencies vacío: inconsistencia de empaquetado frente a requirements; no asumir instalación directa en Python 3.12.

`extract_pois.py` valida geometrías según configuración, deduplica por osmid+element_type y exporta GPKG/GeoJSON; hay funciones de estadísticas y tests. `extract_sport_facilities.py` clasifica, calcula áreas reproyectadas, elimina líneas y polígonos contenidos del mismo tipo. La contención no prueba duplicidad: una cancha puede estar dentro de un complejo válido.

Riesgos críticos: exclusión por nombres/operadores educativos y recintos educativos; contrario al objetivo UAGRM. AreaCalculator completa faltantes con valores por deporte/tipo: inadmisible para este proyecto. No importar superficies imputadas ni convertir nodos a canchas ficticias. La fecha configurada de extracción debe conservarse con fuente y consulta.

No se encontró archivo de licencia permisiva ni Docker en el inventario revisado. No copiar módulos o tests sin permiso verificable; usar solo como referencia conceptual y escribir procesamiento propio sencillo. No tiene integración directa Supabase: exportaciones interoperables serían el puente. Reimplementación mínima del control de datos 3-5 h; adaptar todo el pipeline agrega dependencias innecesarias y queda bloqueado por licencia.

## EmergenciasMvp

Monorepo con frontend React/Vite/TS, libs/emergencias_common, cuatro servicios FastAPI (intake, dispatch, geospatial, notification), mock-organismo, gateway Nginx y supabase/migrations. Tiene tests por servicio, no ejecutados. Su dominio, eventos y despliegue Lambda exceden el proyecto.

Frontend: React ^18.3.1, Leaflet ^1.9.4, React Leaflet ^4.2.1, supabase-js ^2.43, Vite ^5.3.1, TS ^5.4.5, router ^6.23.1, idb ^8, PWA ^0.20. Backend s1: FastAPI >=0.110,<1, uvicorn >=0.29,<1, Mangum >=0.17,<1; biblioteca común Python >=3.11, supabase >=2.4, boto3 >=1.34, Pydantic >=2.6.

`docker-compose.yml` arranca siete servicios, usa Dockerfile.dev para FastAPI, frontend node:20-slim que instala npm al iniciar; no es producción reproducible. Dockerfile de s1 usa imagen AWS Lambda Python 3.12, no servidor uvicorn convencional. `gateway/nginx.conf` enruta /reports y /dispatch, refleja origen CORS; no copiar política indiscriminada. `frontend/src/lib/api.ts` consume VITE_API_BASE_URL.

`libs/.../supabase_client.py` usa SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY, con fallback AWS Secrets Manager. No se leyeron archivos secretos. `supabase/migrations/0001_extensions.sql` habilita PostGIS; las demás definen esquema, RLS, funciones RPC y vistas geo. No hay PostgreSQL local en Compose; Supabase es externo.

`frontend/src/hooks/useSession.ts` consulta sesión y escucha Auth. Sin embargo `services/s2-dispatch/app/main.py` permite asignar/actualizar mediante cliente privilegiado sin dependencia de autenticación en esos endpoints: tener login y RLS no protege automáticamente una API que usa service_role. No replicar ese patrón.

No se encontró licencia de reutilización en archivos revisados: no copiar Dockerfiles, hooks ni cliente. Inspirarse únicamente en separación de configuración, comunicación HTTP y pruebas. Para este proyecto escribir dos Dockerfiles propios y proxy del frontend, sin AWS, eventos ni servicios adicionales. Esfuerzo propio estimado 2-4 h; portar arquitectura completa no se recomienda.

## Decisión

Proyecto limpio, reutilización acotada de fastapi-with-postgis MIT y, si aporta ahorro real, fragments de maps MIT con avisos. Crear THIRD_PARTY_NOTICES en implementación; registrar origen y archivos derivados. Las licencias del código no sustituyen la procedencia ODbL de los datos. Bloqueadores principales: pertenencia universitaria, geometrías verificadas, definición del esquema propio (el SQL común del Grupo 2 ya no es dependencia) y permisos de reutilización ausentes en dos repositorios.

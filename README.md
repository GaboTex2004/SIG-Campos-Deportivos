# SIG Deportivo UAGRM
Grupo 18 · INF442-SA. Aplicación académica pública de lectura; no es una publicación institucional oficial.

## Estado real
Se implementaron fuentes de interfaz, API modular, CLI GIS y configuración Docker. **Esta entrega aún no cumple todos los criterios de ejecución**: el entorno de trabajo denegó acceso a Docker y a los registros npm/PyPI. Falta generar package-lock.json, instalar dependencias y validar build, navegador y topología. Ver Docs/ESTADO_IMPLEMENTACION.md. No hay instalaciones universitarias confirmadas publicadas.

## Arquitectura y estructura
Frontend/ organiza React 18, TypeScript, Vite, Tailwind 3 y Leaflet/React Leaflet por features map, sports y search. Backend/ contiene un monolito FastAPI, core y módulos infrastructure, cartography, catalogs. GIS/ contiene CLI independientes y datos; Database/ reserva contrato común; Docs/ conserva auditoría y resultados. Nginx sirve frontend y proxy /api. Supabase PostgreSQL/PostGIS es externo. Dos servicios permanentes y GIS bajo perfil tools.

## Requisitos y preparación
Windows PowerShell y Docker Desktop con motor Linux accesible, Compose y conexión a registros de imágenes/paquetes. No necesita instalar Python ni Node en Windows. ArcMap/QGIS es externo.
Desde la raíz del repositorio:
```powershell
cd Proyecto
Copy-Item .env.example .env
```
DATABASE_URL puede quedar vacío; API devuelve DB_NOT_CONFIGURED. Cuando exista conexión autorizada, usar rol de lectura y TLS. SUPABASE_URL está reservado y no se usa. FRONTEND_PORT=5173, BACKEND_PORT=8000, APP_ENV=development, LOG_LEVEL=info. Nunca enviar credenciales ni usar VITE_ para secretos.

**Paso pendiente excepcional de esta entrega:** package-lock.json no se pudo generar por bloqueo de red. Antes del primer build, generar el lock real mediante Node en Docker:
```powershell
docker run --rm --mount "type=bind,source=$((Get-Location).Path)/Frontend,target=/app" -w /app node:24.12.0-alpine npm install --package-lock-only --ignore-scripts --no-audit --no-fund
```
Revisar y conservar ese archivo; no sustituir npm ci por resolución no fijada. Una vez disponible:
```powershell
docker compose up -d --build
```
Esta es la ejecución normal con un comando. Actualmente no fue demostrada por el bloqueo del entorno.

## URLs
- http://localhost:5173 — interfaz.
- http://localhost:5173/api/health — proxy.
- http://localhost:8000/api/health — proceso HTTP.
- http://localhost:8000/api/health/db — base, 503 esperado sin configuración.
- http://localhost:8000/docs — Swagger.
URLs previstas; no se verificaron accesibles en esta sesión. Si hay conflicto de puertos, ajustar FRONTEND_PORT/BACKEND_PORT en .env sin detener otros proyectos.

## Desarrollo, logs y detención
```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
docker compose ps
docker compose logs --tail=100
docker compose down
```
down afecta solo este proyecto Compose. El modo desarrollo monta src y app, conserva proxy Vite hacia backend y recarga.

## GIS y pruebas
```powershell
docker compose run --rm gis python scripts/validate.py
docker compose run --rm gis python scripts/classify.py
docker compose run --rm gis python scripts/transform.py
docker compose run --rm gis python scripts/import_data.py
docker compose run --rm gis python scripts/export_data.py --format geojson
docker compose run --rm backend python -m pytest -q
docker compose run --rm gis python -m pytest -q
docker build --target build -t sig-deportivo-frontend-test ./Frontend
docker run --rm sig-deportivo-frontend-test npm test
```
La invocación explícita de gis activa ese servicio del perfil tools. También se puede añadir --profile tools antes de run. No se mantiene servidor GIS. Los resultados persisten mediante bind mounts.

## Datos, bloqueos y licencias
Raw canónico: GIS/data/raw/campos_deportivos_osm_raw.geojson. Hash conservado; datos OpenStreetMap ODbL. No se utiliza proximidad como prueba de pertenencia. Candidatos están separados de confirmed.geojson vacío. El mapa no lee datos pendientes.
Faltan SQL común oficial, evidencias universitarias, perímetros confirmados y plano cartográfico final. No existen migraciones ni importación remota habilitadas. Endpoints de datos están registrados pero bloqueados con 503; nunca devuelven éxito vacío para esconder un fallo.
Ver THIRD_PARTY_NOTICES.md y LICENSES/. No se realizaron commits/pushes.

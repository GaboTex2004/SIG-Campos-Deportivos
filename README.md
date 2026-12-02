# SIG Deportivo UAGRM

Grupo 18 · INF442-SA. Aplicación académica pública de lectura; no es una publicación institucional oficial.

## Estado real (verificado 2026-12-02)

- **Docker y ejecución local:** Operativos. `Frontend/package-lock.json` existe; los contenedores `frontend` (`:5173`) y `backend` (`:8000`) construyen, inician saludables y el proxy Nginx `/api` funciona.
- **Pipeline GIS (perfil `tools`):** Construido y ejecutado con Shapely 2.0.6, GeoPandas 1.0.1 y PyProj 3.7.0. Los 515 elementos OSM crudos pasaron validación topológica OGC (507 `Polygon`, 7 `Point`, 1 `LineString`, 0 duplicados, 0 inválidos).
- **Revisión humana:** Implementada mediante `GIS/scripts/review.py` y almacenamiento independiente en `GIS/data/review/review_manifest.json` (no se sobrescribe al reejecutar `classify.py`). Capas de trabajo QGIS/ArcMap y previsualización interna separadas de datos confirmados.
- **Supabase Cloud:** Conexión TLS de solo lectura verificada (`PostgreSQL 17.12`, `SELECT 1` exitoso). Sin embargo, el esquema `public` tiene **0 tablas** y la extensión **PostGIS (3.3.7 disponible) aún no está habilitada**; falta recibir y autorizar el SQL común oficial del Grupo 2 (ver `Database/DIAGNOSTICO_SCHEMA_PENDIENTE.md`).
- **Datos universitarios:** 515 pendientes, 1 candidato nominal (`node/4062511758` — Estadio Universitario, geometría `Point`), 0 confirmados, 0 descartados. No se publican datos sin verificación ni evidencia.

Ver detalle completo en `Docs/ESTADO_IMPLEMENTACION.md` y guía de continuidad en `AGENTS.md`.

## Arquitectura y estructura

- `Frontend/`: React 18, TypeScript, Vite 5, Tailwind CSS 3, Leaflet 1.9 / React Leaflet 4 y Lucide, organizado por features (`map`, `sports`, `search`). 4 capas independientes (campos deportivos, edificios deportivos, accesos/puntos de interés y senderos/vías), leyenda dinámica, filtros, tabla y ficha sincronizados.
- `Backend/`: Monolito modular FastAPI (`core`, `modules/{infrastructure,cartography,catalogs}`). Solo lectura; consultas parametrizadas PostGIS listas pero bloqueadas con `503 SCHEMA_PENDING` hasta instalar y validar el SQL común.
- `GIS/`: Herramientas CLI independientes (`validate.py`, `review.py`, `classify.py`, `transform.py`, `import_data.py`, `export_data.py`). Exportación separada por capa en GeoJSON, CSV y Shapefile (`EPSG:4326`).
- `Database/`: Contrato pendiente y diagnóstico real de Supabase (`DIAGNOSTICO_SCHEMA_PENDIENTE.md`).
- `Docs/`: Arquitectura, análisis OSM, requisitos SIG y estado real.

## Ejecución con Docker

Desde `Proyecto/`:

```powershell
# Verificar configuración Compose sin exponer secretos
docker compose config --quiet

# Levantar frontend y backend
docker compose up -d --build
docker compose ps
docker compose logs --tail=100
```

### URLs verificadas

- `http://localhost:5173` — interfaz web.
- `http://localhost:5173/api/health` — proxy Nginx hacia backend (`200 OK`).
- `http://localhost:8000/api/health` — salud del proceso HTTP (`200 OK`).
- `http://localhost:8000/api/health/db` — salud DB + estado de PostGIS y tablas del modelo común (`200 OK`, `schema: "pending"`).
- `http://localhost:8000/docs` — documentación Swagger/OpenAPI (`200 OK`).

### Modo desarrollo y detención

```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
docker compose down
```

## Pipeline GIS, revisión humana y pruebas

```powershell
# Construir imagen GIS (perfil tools)
docker compose --profile tools build gis

# 1) Validación topológica y clasificación preservando revisiones humanas
docker compose run --rm gis python scripts/validate.py
docker compose run --rm gis python scripts/review.py init
docker compose run --rm gis python scripts/classify.py
docker compose run --rm gis python scripts/transform.py

# 2) Preparar capas de trabajo para QGIS/ArcMap y previsualización interna (NO publicada)
docker compose run --rm gis python scripts/review.py prepare-qgis

# 3) Registrar una verificación real con evidencia (ejemplo)
# docker compose run --rm gis python scripts/review.py set --id survey/CU-CANCHA01 --status confirmado --entity-type area --codigo CU-CANCHA01 --nombre "Cancha ..." --sede CU --tipo CANCHA_FUTBOL --evidence "Acta/foto campo G18" --verified-at 2026-12-03 --reviewer g18-rev1 --geometry-file data/review/digitized/cancha.geojson

# 4) Preflight dry-run de importación y exportaciones académicas (solo confirmados)
docker compose run --rm gis python scripts/import_data.py
docker compose run --rm gis python scripts/export_data.py --layer all --format all

# 5) Suite completa de pruebas
docker compose run --rm backend python -m pytest -q
docker compose run --rm gis python -m pytest -q
docker build --target build -t sig-deportivo-frontend-test ./Frontend
docker run --rm sig-deportivo-frontend-test npm test
```

## Datos, bloqueadores y licencias

- Raw canónico inmutable: `GIS/data/raw/campos_deportivos_osm_raw.geojson` (SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`, datos OpenStreetMap ODbL).
- Bloqueadores pendientes: SQL común oficial del Grupo 2, habilitación autorizada de PostGIS/esquema en Supabase, verificación de campo con evidencia y digitalización de polígonos UAGRM, y elaboración del plano final en ArcMap/QGIS (`GIS/cartography/GUIA_PLANO_FINAL.md`).
- Licencias y atribuciones: ver `THIRD_PARTY_NOTICES.md` y `LICENSES/`.

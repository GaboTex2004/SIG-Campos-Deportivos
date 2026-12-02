# AGENTS.md — Guía de continuidad técnica (SIG Deportivo UAGRM)

Este archivo orienta a cualquier agente de programación (Gemini, Codex u otros) que retome el desarrollo del **SIG Deportivo UAGRM (Grupo 18 · INF442-SA)**.

## 1. Contexto del proyecto

- **Universidad:** Universidad Autónoma Gabriel René Moreno (UAGRM), Santa Cruz de la Sierra.
- **Materia / Grupo:** Sistemas de Información Geográfica (`INF442-SA`), Grupo 18 — *Campos deportivos*.
- **Repositorio Git:** `Proyecto/` (no modificar ni commitear nada dentro de `../Referencias/`).
- **Naturaleza del MVP:** Aplicación web académica pública de **solo lectura**. Las escrituras geográficas se realizan únicamente mediante procedimientos GIS controlados y autorizados, nunca desde endpoints públicos.

## 2. Arquitectura aprobada (no reemplazar ni sobreingenierizar)

- **Frontend (`Frontend/`):** React 18, TypeScript, Vite 5, Tailwind CSS 3, Leaflet 1.9, React Leaflet 4, Lucide, arquitectura *Feature-Based* (`src/app`, `src/features/{map,sports,search}`, `src/shared`). Servido por Nginx con proxy `/api` → `backend:8000`.
- **Backend (`Backend/`):** Python 3.12, FastAPI, SQLAlchemy 2, psycopg 3, Pydantic, monolito modular ligero (`app/core`, `app/modules/{infrastructure,cartography,catalogs}`).
- **GIS (`GIS/`):** Python 3.12, GeoPandas, Shapely, PyProj, Pyogrio. Pipeline CLI independiente ejecutado bajo demanda en Docker (`profile: tools`).
- **Base de datos (`Database/`):** Supabase Cloud externo (PostgreSQL + PostGIS) según modelo común de integración de los 22 grupos (propuesta Rectorado 2, v1.0).
- **Infraestructura:** Docker Compose con 2 servicios permanentes (`frontend`, `backend`) + 1 servicio bajo demanda (`gis`, perfil `tools`). Sin microservicios, Redis, Kubernetes, login, pagos, reservas ni IA.

## 3. Estructura principal

```text
Proyecto/
├── Frontend/src/{app,features/{map,sports,search},shared,styles}
├── Backend/app/{core,modules/{infrastructure,cartography,catalogs}}
├── GIS/{scripts,tests,data/{raw,processed,rejected,review},cartography}
├── Database/{migrations,seeds,queries,DIAGNOSTICO_SCHEMA_PENDIENTE.md}
├── Docs/{ARQUITECTURA.md,ANALISIS_DATOS.md,REQUISITOS_SIG.md,ESTADO_IMPLEMENTACION.md,...}
├── docker-compose.yml / docker-compose.dev.yml
└── AGENTS.md / README.md / THIRD_PARTY_NOTICES.md
```

## 4. Comandos principales (ejecutar desde `Proyecto/`)

```powershell
# Validar configuración Compose sin exponer secretos
docker compose config --quiet

# Levantar / reconstruir servicios permanentes
docker compose up -d --build
docker compose ps
docker compose logs --tail=100

# Pipeline GIS (perfil tools bajo demanda)
docker compose --profile tools build gis
docker compose run --rm gis python scripts/validate.py
docker compose run --rm gis python scripts/review.py init
docker compose run --rm gis python scripts/classify.py
docker compose run --rm gis python scripts/transform.py
docker compose run --rm gis python scripts/spatial_select.py --buffer-m 150
docker compose run --rm gis python scripts/review.py prepare-qgis
docker compose run --rm gis python scripts/import_data.py
docker compose run --rm gis python scripts/export_data.py --layer all --format all

# Previsualización HTTP local de candidatos (bajo demanda, sin servicio permanente)
docker compose run --rm -p 127.0.0.1:8085:8085 gis python -m http.server 8085 --bind 0.0.0.0 --directory data/review

# Pruebas automatizadas
docker compose run --rm backend python -m pytest -q
docker compose run --rm gis python -m pytest -q
docker build --target build -t sig-deportivo-frontend-test ./Frontend
docker run --rm sig-deportivo-frontend-test npm test
```

## 5. Modelo de datos común (objetivo)

- Tablas objetivo: `grupo`, `sede`, `unidad`, `area`, `edificio`, `tipo_area`, `tipo_punto`, `tipo_via`, `punto_interes`, `via`, `via_nodo`, `foto` (+ `ambiente`, `tipo_ambiente`).
- Convenciones: español `snake_case`, singular, `geom` en `EPSG:4326`, polígonos `MultiPolygon`, líneas `LineString`, superficies/longitudes con `geography` en metros (`ST_Area(geom::geography)`), `grupo_id = 18` para aportes del grupo, claves foráneas resueltas por `codigo` (`[A-Z0-9-]+`).

## 6. Reglas estrictas sobre datos reales

1. **Raw inmutable:** `GIS/data/raw/campos_deportivos_osm_raw.geojson` (SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`, 515 elementos OSM ODbL). Nunca modificar.
2. **Sin pertenencia asumida:** No publicar elementos OSM privados o municipales como UAGRM. El único candidato nominal (`node/4062511758`, Estadio Universitario) es un `Point` y requiere verificación de campo y digitalización de perímetro.
3. **Preservación de revisiones humanas:** Todas las decisiones humanas se almacenan en `GIS/data/review/review_manifest.json` (gestionado por `scripts/review.py`). `classify.py` lee ese manifiesto y **nunca** sobrescribe revisiones existentes.
4. **Geometrías y superficies:** No reparar silenciosamente geometrías inválidas; preservar agujeros en `Polygon -> MultiPolygon`; no fabricar superficies a partir de puntos; no exportar colecciones vacías como entregas completas.
5. **Fail-closed en API:** Mientras no exista el SQL común instalado en Supabase, todos los endpoints de datos devuelven `503 SCHEMA_PENDING` y nunca respuestas vacías ficticias.

## 7. Estado actual de funcionalidades

- **Implementado y probado:**
  - Docker Compose (`frontend` + `backend` saludables, proxy Nginx `/api`, `gis` perfil `tools`).
  - Pipeline GIS completo con Shapely 2.0.6, GeoPandas 1.0.1, PyProj 3.7.0 (`validate.py`, `review.py`, `classify.py`, `transform.py`, `import_data.py` dry-run, `export_data.py` 4 capas × 3 formatos).
  - Flujo de revisión humana (`review_manifest.json`, CLI `review.py` con `set`/`import-csv`/`import-geojson`, plantilla `plantilla_digitalizacion_grupo18.csv`, capas de trabajo QGIS/ArcMap y previsualización HTTP interna con URL oficial `tile.openstreetmap.org`).
  - Herramienta de selección espacial universitaria (`spatial_select.py`) ejecutada sobre `campos_deportivos_osm_raw.geojson` (515) + extracción complementaria de El Vallecito (`GIS/data/raw/vallecito/campos_deportivos_vallecito_raw.geojson`, 19, vía `extract_vallecito.py`), deduplicando por `@id` (534 totales) frente a 3 límites candidatos (`way/165843591`, `way/326801503`, `way/352339564`): **26 candidatos espaciales** (`13 contenido`, `0 intersectado`, `13 cercano`, `508 exterior`; 21 Campus/CU + 5 El Vallecito) con `area_m2_preliminar` (`EPSG:32720`, `null` en puntos). Auditoría geométrica documentada en `Docs/AUDITORIA_DUPLICADOS_GIS.md`.
  - Modo de trabajo local (`DATA_SOURCE=geojson`, default `postgis`, bloqueado en `APP_ENV=production`, puertos en `127.0.0.1` vía `BIND_HOST`) en Backend (`app/modules/cartography/local_geojson.py`) leyendo `./GIS/data:/gis-data:ro`, y Frontend con búsqueda bilingüe ES/EN (`searchDictionary.ts`), filtros facetados con resolución de incompatibilidades, controlador único de viewport sin saltos ni geometrías duplicadas, tabla y fichas con OSM ID, superficie preliminar y enlace a OpenStreetMap.
  - Documentación de cierre Día 1 y arranque para compañeros: `Docs/GUIA_COMPANEROS.md`, `iniciar-local.ps1`, `Docs/RESUMEN_PROYECTO.md`, `Docs/PENDIENTES_ENTREGA.md` y `Docs/AUDITORIA_DUPLICADOS_GIS.md`.
  - Backend FastAPI de lectura con contratos y consultas parametrizadas PostGIS para `/areas`, `/areas/{codigo}`, `/edificios`, `/puntos-interes`, `/vias`, `/sedes`, `/catalogos`, `/leyenda`, `/mapa/geojson`, bloqueadas automáticamente por `require_common_schema` cuando falta el esquema.
  - Frontend integrado con 4 capas independientes (`Campos deportivos`, `Edificios deportivos`, `Accesos y puntos de interés`, `Senderos y vías`), mapa base configurable (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`) con manejo visual de errores de teselas, leyenda dinámica, filtros sincronizados con mapa/tabla/ficha y manejo de errores.
- **Pendiente / Bloqueado:**
  - SQL común oficial del Grupo 2 (Rectorado 2) no recibido ni instalado en Supabase (`PostGIS` ya está habilitado — `postgis: true` en `/api/health/db`, pero `public` tiene 0 tablas; `SCHEMA_PENDING` sigue activo).
  - Verificación en campo, evidencia institucional y digitalización de perímetros reales UAGRM (actualmente 0 confirmados).
  - Adaptador de escritura transaccional `--execute` en `import_data.py` (bloqueado hasta recibir SQL oficial y autorización expresa).
  - Plano cartográfico definitivo en ArcMap/QGIS (guía lista en `GIS/cartography/GUIA_PLANO_FINAL.md`).

## 8. Seguridad y restricciones operativas

- Nunca imprimir, loguear ni commitear `.env`, `DATABASE_URL`, contraseñas, tokens ni `service_role` keys.
- No ejecutar DDL, migraciones remotas, importaciones remotas, `git commit` ni `git push` sin autorización expresa del usuario.
- No ejecutar `git reset --hard`, `docker system prune` ni detener contenedores ajenos.
- Conservar avisos de licencia MIT (`LICENSES/`, `THIRD_PARTY_NOTICES.md`) y atribución OpenStreetMap (ODbL).

# AGENTS.md — Guía de continuidad técnica (SIG Deportivo UAGRM)

> **OBLIGATORIO AL INICIAR CUALQUIER SESIÓN:** leer `MEMORIA.md` antes de analizar, planificar o modificar código.
>
> `MEMORIA.md` es la **memoria temporal/de trabajo** del agente: estado vivo, bloqueadores, decisiones recientes y datos que deben recordarse siempre. Se puede actualizar, resumir o depurar cuando la información quede obsoleta; no es documentación histórica ni una lista de tareas.
>
> La **lista canónica de tareas pendientes** está en `Docs/ESPECIFICACIONES.md`.
>
> Orden de lectura recomendado: `MEMORIA.md` → este archivo → `Docs/ESPECIFICACIONES.md` → documentación específica y código.

## 0. Protocolo de memoria y trabajo

1. **Leer `MEMORIA.md` al inicio.** Si falta o está desactualizada, reconstruirla con evidencia del repositorio.
2. **Actualizar `MEMORIA.md` al cerrar un bloque de trabajo.** Mantenerla corta (idealmente ≤ 80 líneas): estado, bloqueadores, decisiones y próximos pasos. Eliminar lo resuelto.
3. **No guardar en `MEMORIA.md`**: secretos, `DATABASE_URL`, tokens, logs completos, volcados de datos ni detalle extenso de tareas. Ese detalle va en `Docs/ESPECIFICACIONES.md` o en los docs del proyecto.
4. **Jerarquía de verdad:** código + pruebas ejecutadas > `Docs/ESTADO_IMPLEMENTACION.md` > `MEMORIA.md`. Si hay conflicto, verificar y corregir la documentación.
5. **No afirmar que algo funciona sin evidencia.** Si no se ejecutó Docker, pruebas o una consulta real, decirlo explícitamente.
6. **No hacer `git commit`, `git push`, DDL remoto, migraciones ni importaciones remotas sin autorización expresa del usuario.**
7. **Rama de desarrollo:** `sebas` (derivada de `Antony`). `main` es la base estable. No reescribir historia ni cambiar de rama sin autorización.
8. **Repositorio:** https://github.com/GaboTex2004/SIG-Campos-Deportivos

## 1. Contexto del proyecto

- **Universidad:** Universidad Autónoma Gabriel René Moreno (UAGRM), Santa Cruz de la Sierra.
- **Materia / Grupo:** Sistemas de Información Geográfica (`INF442-SA`), Grupo 18 — *Campos deportivos*.
- **Naturaleza del MVP:** Aplicación web académica pública de **solo lectura**. Las escrituras geográficas se realizan únicamente mediante procedimientos GIS controlados y autorizados, nunca desde endpoints públicos.
- **Objetivo:** localizar, visualizar, clasificar y consultar instalaciones deportivas de la UAGRM (canchas, coliseos, accesos y senderos), con superficies, filtros y plano cartográfico final.

## 2. Arquitectura aprobada (no reemplazar ni sobreingenierizar)

- **Frontend (`Frontend/`):** React 18, TypeScript, Vite 5, Tailwind CSS 3, Leaflet 1.9, React Leaflet 4, Lucide. Arquitectura *feature-based* (`src/app`, `src/features/{map,sports,search}`, `src/shared`). Nginx sirve el build y hace proxy `/api` → `backend:8000`.
- **Backend (`Backend/`):** Python 3.12, FastAPI, SQLAlchemy 2, psycopg 3, Pydantic. Monolito modular ligero (`app/core`, `app/modules/{infrastructure,cartography,catalogs}`). API pública de solo lectura.
- **GIS (`GIS/`):** Python 3.12, GeoPandas, Shapely, PyProj, Pyogrio. Pipeline CLI independiente ejecutado bajo demanda en Docker (`profile: tools`).
- **Base de datos (`Database/`):** Supabase Cloud externo (PostgreSQL + PostGIS) con **esquema propio del Grupo 18**, compatible con ArcGIS. **Decisión 2026-12-03:** no se depende del SQL común del Grupo 2; el esquema se diseña, versiona e instala desde este repositorio.
- **Infraestructura:** Docker Compose con 2 servicios permanentes (`frontend`, `backend`) + 1 servicio bajo demanda (`gis`, perfil `tools`). Sin microservicios, Redis, Kubernetes, login, pagos, reservas ni IA.

## 3. Estructura principal

```text
Proyecto/
├── Frontend/src/{app,features/{map,sports,search},shared,styles}
├── Backend/app/{core,modules/{infrastructure,cartography,catalogs}}
├── GIS/{scripts,tests,data/{raw,processed,rejected,review},cartography}
├── Database/{migrations,seeds,queries,DIAGNOSTICO_SCHEMA_PENDIENTE.md}
├── Docs/{ARQUITECTURA.md,ANALISIS_DATOS.md,REQUISITOS_SIG.md,ESTADO_IMPLEMENTACION.md,ESPECIFICACIONES.md,...}
├── docker-compose.yml / docker-compose.dev.yml
└── AGENTS.md / MEMORIA.md / README.md / THIRD_PARTY_NOTICES.md
```

## 4. Comandos principales (ejecutar desde la raíz del repositorio)

```powershell
# Verificar configuración Compose sin exponer secretos
docker compose config --quiet

# Levantar / reconstruir servicios permanentes
docker compose up -d --build
docker compose ps
docker compose logs --tail=100

# Modo local sin Supabase (solo desarrollo; bloqueado en producción)
$env:DATA_SOURCE="geojson"
docker compose up -d --build

# Alternativa: script de arranque local
.\iniciar-local.ps1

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

# Previsualización HTTP local de candidatos (bajo demanda)
docker compose run --rm -p 127.0.0.1:8085:8085 gis python -m http.server 8085 --bind 0.0.0.0 --directory data/review

# Pruebas automatizadas
docker compose run --rm backend python -m pytest -q
docker compose run --rm gis python -m pytest -q
docker build --target build -t sig-deportivo-frontend-test ./Frontend
docker run --rm sig-deportivo-frontend-test npm test
```

## 5. Modelo de datos propio (objetivo)

- Tablas objetivo: `sede`, `unidad`, `area`, `edificio`, `tipo_area`, `tipo_punto`, `tipo_via`, `punto_interes`, `via`, `foto` (+ catálogo de deportes y tablas de control).
- Geometrías compatibles con ArcGIS y con el tipo real de cada capa: `sede`, `area` y `edificio` como `MultiPolygon`; `punto_interes` como `Point`; `via` como `LineString`, todo en `EPSG:4326` (corrección 2026-12-04). No se convierten puntos/líneas en polígonos con buffers ni anchos inventados.
- Convenciones: español `snake_case`, singular, `geom` en `EPSG:4326`, superficies/longitudes con `geography` en metros (`ST_Area(geom::geography)`), `grupo_id = 18` para aportes del grupo, claves foráneas resueltas por `codigo` (`[A-Z0-9-]+`).
- Códigos de ejemplo: `CU-CANCHA01`, `CU-COL01`, `CU-ENT01`, `CU-V001`. Coordinar numeración para evitar colisiones entre grupos.

## 6. Reglas estrictas sobre datos reales

1. **Raw inmutable:** `GIS/data/raw/campos_deportivos_osm_raw.geojson` (SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`, 515 elementos OSM ODbL). **Nunca modificar.** La extracción complementaria de El Vallecito tiene SHA-256 `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a` (19 elementos).
2. **Sin pertenencia asumida:** No publicar elementos OSM privados, municipales o comerciales como UAGRM. La cercanía o contención espacial **no prueba propiedad**. El único candidato nominal (`node/4062511758`, *Estadio Universitario*) es un `Point` y requiere verificación de campo y digitalización de perímetro.
3. **Preservación de revisiones humanas:** Todas las decisiones se almacenan en `GIS/data/review/review_manifest.json` (gestionado por `scripts/review.py`). `classify.py` lee ese manifiesto y **nunca** sobrescribe revisiones existentes.
4. **Geometrías y superficies:** No reparar silenciosamente geometrías inválidas; preservar agujeros al promover `Polygon -> MultiPolygon`; no fabricar superficies a partir de puntos; no inferir capacidad, material o acceso sin evidencia. No exportar colecciones vacías como si fueran entregas completas.
5. **Fail-closed en API:** Mientras no exista el esquema propio instalado en Supabase, los endpoints de datos devuelven `503 SCHEMA_PENDING`; nunca respuestas vacías ficticias.
6. **Modo local:** `DATA_SOURCE=geojson` es solo para desarrollo/revisión, está bloqueado en `APP_ENV=production` y nunca debe mezclarse con datos confirmados publicados.

## 7. Estado actual (reportado al 2026-12-02; revalidar antes de afirmar)

- **Docker y ejecución local:** reportados operativos (`frontend` + `backend` saludables, proxy Nginx `/api`, `gis` bajo perfil `tools`). Puertos por defecto en `127.0.0.1` (`BIND_HOST`).
- **GIS:** pipeline completo con Shapely 2.0.6, GeoPandas 1.0.1, PyProj 3.7.0; validación de 515 elementos (507 `Polygon`, 7 `Point`, 1 `LineString`, 0 inválidos, 0 duplicados). Selección espacial: **26 candidatos** (`13 contenido`, `0 intersectado`, `13 cercano` ≤ 150 m, `508 exterior`) sobre 534 elementos deduplicados y 3 límites candidatos OSM.
  - **21 de Campus/CU** (11 `contenido` + 10 `cercano`) + **5 de El Vallecito** (2 `contenido` + 3 `cercano`). Cuando el resumen del proyecto habla de “21 candidatos”, se refiere solo a Campus/CU; el total real es **26**.
- **Datos universitarios:** **0 confirmados**, **0 descartados**. `review_manifest.json` contiene **15 levantamientos `pendiente`** de Campus/CU digitalizados en Google Earth (`survey/<codigo>`). El Grupo 18 declara el conjunto completo y de la UAGRM, pero falta evidencia verificable. El Vallecito queda diferido. Informe: `GIS/data/review/digitized/campus_modulos_15_informe.md`.
- **Supabase:** conexión TLS de solo lectura verificada (PostgreSQL 17.12); **PostGIS habilitado**; `public` con **0 tablas**; `GET /api/health/db` devuelve `schema: "pending"` y los endpoints de datos siguen en `503 SCHEMA_PENDING`.
- **Frontend:** 4 capas independientes (campos deportivos, edificios deportivos, accesos/puntos de interés, senderos/vías), búsqueda bilingüe ES/EN, filtros facetados, tabla y ficha sincronizadas, leyenda y mapa base OSM. Modo local con candidatos y límites claramente separados.
- **GIS/exportación:** `export_data.py` listo y probado con fixtures; no hay entrega cartográfica real porque no existen registros confirmados.
- **Pendiente/bloqueado:** ver `Docs/ESPECIFICACIONES.md`. Resumen: instalación autorizada del esquema propio en Supabase, evidencia de las 15 instalaciones digitalizadas, digitalización de accesos/senderos (`LineString`), ejecución remota autorizada de `--execute`, validación PostGIS/navegador, exportación final y plano ArcMap/QGIS.

## 8. Seguridad y restricciones operativas

- Nunca imprimir, loguear ni commitear `.env`, `DATABASE_URL`, contraseñas, tokens ni `service_role` keys.
- No ejecutar DDL, migraciones remotas, importaciones remotas, `git commit` ni `git push` sin autorización expresa del usuario.
- No ejecutar `git reset --hard`, `docker system prune` ni detener contenedores ajenos.
- No modificar `Docs/Referencias/` ni los repositorios de `Referencias/`; son insumos de solo lectura. ArcMap/QGIS es software externo.
- No habilitar escrituras públicas ni endpoints de escritura: el MVP es de solo lectura.
- Conservar avisos de licencia MIT (`LICENSES/`, `THIRD_PARTY_NOTICES.md`) y atribución OpenStreetMap (ODbL).
- No copiar código de repositorios sin licencia verificable; registrar cualquier derivación en `THIRD_PARTY_NOTICES.md`.

## 9. Criterios de cierre (definition of done)

1. Esquema propio versionado e instalado con autorización; `/api/health/db` → `schema: "ready"`.
2. Al menos una instalación real confirmada con evidencia, geometría válida, código estable y superficie calculada.
3. Importación transaccional e idempotente por `codigo`, con `grupo_id=18`, rollback y pruebas.
4. Web funcionando en `DATA_SOURCE=postgis` con datos confirmados (sin filtrar candidatos pendientes), incluyendo geometrías por capa (`MultiPolygon`/`Point`/`LineString`), agujeros, búsqueda, filtros, tabla, ficha y móvil.
5. Exportaciones GeoJSON/CSV/Shapefile y plano final en ArcMap/QGIS con leyenda, tabla y fuente de datos.
6. Pruebas Backend/GIS/Frontend y ensayo de exposición completados; documentación y `MEMORIA.md` actualizados.

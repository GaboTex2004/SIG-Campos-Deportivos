# MEMORIA.md — Memoria temporal de trabajo

> **Leer al inicio de cada sesión. Actualizar al cierre.**
> Esta memoria es temporal: agregar lo esencial, eliminar lo resuelto y mantenerla corta (idealmente ≤ 80 líneas).
> No guardar secretos, `DATABASE_URL`, tokens, logs ni volcados de datos. El detalle de tareas va en `Docs/ESPECIFICACIONES.md`.
> Última actualización: **2026-12-03**.

## Identidad

- **Proyecto:** SIG Deportivo UAGRM — Grupo 18 · INF442-SA. Aplicación académica pública de **solo lectura**.
- **Repositorio:** https://github.com/GaboTex2004/SIG-Campos-Deportivos
- **Rama de desarrollo:** `Antony` (actual). `main` = base estable.
- **Stack:** React 18 + TypeScript + Vite + Tailwind + Leaflet | FastAPI + SQLAlchemy + psycopg | GIS CLI con GeoPandas/Shapely/PyProj | Supabase PostgreSQL/PostGIS | Docker Compose.

## Estado vivo (reportado 2026-12-03; revalidar antes de afirmar)

- **Decisión 2026-12-03:** se abandona la dependencia del SQL común del Grupo 2; el Grupo 18 diseñará su **esquema propio PostGIS compatible con ArcGIS**. **Todas las capas** se guardan como `MultiPolygon` (EPSG:4326). Los accesos/senderos solo se cargan con huella poligonal real; no se convierten puntos/líneas con buffers inventados.
- **Datos:** 515 OSM raw válidos (507 Polygon, 7 Point, 1 LineString, 0 inválidos) + 19 de El Vallecito = **534 deduplicados**.
- **Límites:** 3 candidatos OSM no oficiales (`way/165843591`, `way/326801503`, `way/352339564`).
- **Selección espacial:** **26 candidatos** (`13 contenido`, `0 intersectado`, `13 cercano` ≤ 150 m, `508 exterior`).
  - **21 Campus/CU** = 11 dentro + 10 cercanos.
  - **5 El Vallecito** = 2 dentro + 3 cercanos.
  - **Ojo:** cuando el resumen del proyecto dice “21 candidatos”, se refiere solo a Campus/CU; el total real es **26**.
- **Digitalización Google Earth (2026-12-03 — Fase A local):** **15 instalaciones únicas** de Campus/CU (13 `area` + 2 `edificio`; `Polideportivo UAGRM.kmz` duplica el KML). Todas `MultiPolygon` válidas, sin autointersecciones ni solapes, 117,26–8 922,33 m². Marcadas como `confirmado` (`verified_at=2026-12-03`, `evidence="Digitalización Google Earth Pro (Grupo 18), 2026-12-03"`) en `review_manifest.json`; **0 descartadas**. `classify → transform` generó `transformed_confirmed.geojson` con 15 registros e `import_data.py` dry-run validó 15 filas (`eligible: true`).
- **Supabase:** conexión TLS de solo lectura OK, PostgreSQL 17.12, **PostGIS habilitado**, `public` con **0 tablas**, `schema: "pending"`. Endpoints de datos → `503 SCHEMA_PENDING`. **Decisión 2026-12-03:** solo dejar el SQL listo; no instalar todavía.
- **Datos reales:** Fase A activa en local sin acta ni foto (solo nota de fuente Google Earth Pro). Para entrega formal/Supabase (Fase B), sigue pendiente reunir evidencia documental/fotográfica y resolver `CAMPUS-POLI01` vs OSM `way/310141580` (*Cancha Municipal*) y tipo `CAMPUS-POLI01`/`CU-POLI01`. El Vallecito queda diferido.
- **Modo local:** `DATA_SOURCE=geojson` activo en local (backend `127.0.0.1:8000` + frontend Vite `127.0.0.1:5173`) sirviendo las 15 instalaciones confirmadas sin Supabase; bloqueado con `APP_ENV=production`. Default: `postgis`.
- **App:** 4 capas (campos, edificios, accesos/puntos, senderos/vías), búsqueda ES/EN, filtros, tabla, ficha, leyenda y mapa OSM. Candidatos y límites se muestran separados y con advertencia.
- **GIS:** `validate → review → classify → transform → spatial_select → import_data (dry-run) → export_data` ejecutado hasta `import_data` dry-run (`15` filas). `--execute` sigue bloqueado.
- **Pruebas:** Backend (`7 passed`) y Frontend (`6 passed`) OK en local; en `GIS/tests` local fallan 2 de 12 tests por falta de `geopandas` y CRLF de Windows en `RAW` (revalidar en contenedor Linux Docker). Chrome DevTools no conectado en esta sesión (falta depuración remota).

## Bloqueadores actuales

1. El **esquema propio** tiene borrador (`001_sig_deportivo_schema.sql`) y catálogos (`002_seed_catalogos.sql`); Backend/importador/clasificador/exportador ya exigen polígonos en capas confirmadas. Falta **validar el SQL en un PostGIS local**; no se instala en Supabase por ahora.
2. Para **Fase B / entrega formal**: falta evidencia documental/fotográfica verificable para las 15 instalaciones (en Fase A solo llevan nota de fuente), y accesos/senderos siguen sin huella poligonal. No hay datos ArcGIS recibidos.
3. Falta implementar la **importación transaccional `--execute`** y validar el modo `postgis`.
4. Faltan **exportación final** y **plano cartográfico en ArcMap/QGIS**.
5. Faltan pruebas finales en navegador, ensayo y respaldo de exposición.

## Reglas que no se rompen

- Raw principal **inmutable**: SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`. El Vallecito: `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a`.
- **Cercanía o contención espacial ≠ pertenencia UAGRM.** No publicar candidatos como confirmados.
- Solo `confirmado` con **evidencia + fecha + revisor**; las revisiones humanas nunca se sobrescriben.
- **No inventar** geometrías, superficies, capacidades, materiales ni accesos. Preservar agujeros y `MultiPolygon`.
- **Fail-closed:** sin esquema propio instalado, `503 SCHEMA_PENDING`; nunca éxito vacío.
- **Solo lectura** en la web pública; sin escrituras, login, reservas ni rutas.
- **No** secretos en repo/logs; **no** commit/push/DDL/importación remota sin autorización.
- Conservar licencias MIT y atribución OpenStreetMap (ODbL).

## Próximo paso recomendado

1. Validar visualmente las 15 instalaciones en el navegador (`http://127.0.0.1:5173`) y correr `GIS/tests` dentro de Docker cuando esté disponible.
2. Validar `001_sig_deportivo_schema.sql` y `002_seed_catalogos.sql` en un PostGIS local y revisar el SQL final. No instalar en Supabase sin autorización.
3. Para Fase B: reunir evidencia documental/fotográfica de las 15 instalaciones, resolver `CAMPUS-POLI01` vs OSM `way/310141580` (*Cancha Municipal*) y tipo de `CAMPUS-POLI01`/`CU-POLI01`, y digitalizar accesos/senderos si existe huella real.
4. Implementar `--execute` con autorización; validar `postgis`, exportar y armar el plano.

## Dónde mirar

- Tareas y criterios de aceptación: `Docs/ESPECIFICACIONES.md`.
- Reglas técnicas: `AGENTS.md`.
- Estado detallado: `Docs/ESTADO_IMPLEMENTACION.md` y `Docs/PENDIENTES_ENTREGA.md`.
- Requisitos académicos: `Docs/REQUISITOS_SIG.md`.
- Datos: `GIS/data/review/review_manifest.json`, `GIS/data/processed/spatial_selection_report.json`, `GIS/data/review/qgis_work/spatial_candidates_review.csv`.
- Obtención de datos: `Docs/GUIA_OBTENCION_DATOS.md`.
- Esquema SQL: `Database/migrations/001_sig_deportivo_schema.sql` y `002_seed_catalogos.sql`.
- Ejecución para compañeros: `Docs/GUIA_COMPANEROS.md`.
- Plano final: `GIS/cartography/GUIA_PLANO_FINAL.md`.

# MEMORIA.md — Memoria temporal de trabajo

> **Leer al inicio de cada sesión. Actualizar al cierre.**
> Esta memoria es temporal: agregar lo esencial, eliminar lo resuelto y mantenerla corta (idealmente ≤ 80 líneas).
> No guardar secretos, `DATABASE_URL`, tokens, logs ni volcados de datos. El detalle de tareas va en `Docs/ESPECIFICACIONES.md`.
> Última actualización: **2026-12-05**.

## Identidad

- **Proyecto:** SIG Deportivo UAGRM — Grupo 18 · INF442-SA. Aplicación académica pública de **solo lectura**.
- **Repositorio:** https://github.com/GaboTex2004/SIG-Campos-Deportivos
- **Rama de desarrollo:** `sebas` (actual). `main` = base estable.
- **Stack:** React 18 + TypeScript + Vite + Tailwind + Leaflet | FastAPI + SQLAlchemy + psycopg | GIS CLI con GeoPandas/Shapely/PyProj | Supabase PostgreSQL/PostGIS | Docker Compose.

## Estado vivo (verificado 2026-12-04)

- **Modelo mixto (corrección):** `area`/`edificio`/`sede` → `MultiPolygon`; `punto_interes` → `Point`; `via` → `LineString` (EPSG:4326). No se convierten puntos/líneas con buffers ni anchos inventados.
- **SQL propio:** `001`/`002` aplicados dos veces en PostGIS 16 local (idempotentes). `v_mapa` incluye `area_m2`, `longitud_m` y `deportes`. `public` en Supabase sigue con **0 tablas** y `schema: "pending"`.
- **Datos:** 515 OSM raw válidos (507 Polygon, 7 Point, 1 LineString) + 19 El Vallecito = **534 deduplicados**. Límites candidatos: 3. Selección espacial: **26 candidatos** (13 contenido, 0 intersectado, 13 cercano ≤ 150 m, 508 exterior).
- **Digitalización Google Earth:** **15 instalaciones** de Campus/CU (13 `area` + 2 `edificio`), válidas, 117,26–8 922,33 m². Ahora **`pendiente`**, `evidence=null`, `verified_at=null`; se asignaron `sports` por nombre/tipo. **0 confirmadas, 0 descartadas**.
- **Pipeline regenerado:** `classify` → 530 pendientes / 0 confirmados; `transform` → 530 transformados / 0 rechazados / 0 confirmados; `transformed_confirmed.geojson` vacío; dry-run de importación → 0 filas, no elegible, sin errores.
- **Reconciliación OSM:** `reconcile_osm.py` generó `GIS/data/review/digitized/osm_reconciliation_report.{json,md}`. Resultado: 8 coinciden, 2 solapan principal, 1 solapa parcial, 1 cercano ≤10 m, 1 cercano ≤50 m, 2 sin coincidencia. Coincidir con OSM **no confirma** pertenencia.
- **Backend:** áreas devuelven `sports` desde `area_deporte`/`deporte`; el modo local GeoJSON usa `_normalized.sports`. La API acepta `deporte` (código o alias) y filtra en PostGIS y en modo local. `REQUIRED_SCHEMA_TABLES` incluye `deporte` y `area_deporte`.
- **Importador `--execute`:** implementado con transacción única, upsert idempotente por `codigo`, FKs por código, `grupo_id=18`, `area_deporte`, registro en `carga` y rollback. Probado en PostGIS local: 2 ejecuciones = 4 filas; rollback deja 0 filas parciales. Requiere `DATABASE_URL` y `SIG_ALLOW_DB_WRITE=1`.
- **Frontend:** visor y editor local de capas ArcGIS (`.zip` / `.shp` + `.dbf` + `.prj` / `.geojson`) en memoria del navegador (sin BD), incluyendo carga en 1 clic de la tabla combinada (`GIS/scripts/build_combined_table.py`, 30 polígonos = 15 digitalizados + 15 OSM), edición de celdas/campos y descarga CSV/GeoJSON.
- **Frontend — rediseño visual (2026-12-05):** mapa a pantalla completa (`100dvh`, sin barras), base Esri Dark Gray Canvas + referencia, UI "liquid glass" oscura: dock flotante (título, estado, búsqueda Spotlight, chips de filtros, sedes, capas locales), ficha flotante, controles de zoom/ubicación/capas, leyenda compacta y *bottom sheet* con tabla + pestaña de datos locales. Paleta por capa forzada en cliente (`mapConfig.ts`), marcadores `divIcon` con glow y halo solo en ≤180 polígonos. Lógica de filtros/búsqueda/Supabase intacta.
- **Pruebas:** GIS **13 passed**; Backend **7 passed**; Frontend **10 passed** (build `tsc --noEmit && vite build` OK, 2026-12-05). `.gitattributes` fija LF en `GIS/data/raw/**` y los hashes canónicos coinciden.

## Bloqueadores actuales

1. **Supabase:** esquema propio validado solo en local; falta autorización para instalar en Supabase y ejecutar `--execute` remoto.
2. **Evidencia:** las 15 instalaciones siguen sin acta/foto/documento verificable; no se confirman por declaración ni por coincidencia OSM.
3. **Accesos/senderos:** sin geometría real; no se inventan buffers.
4. **Exportación/plano:** `export_data.py` falla cerrado sin confirmados; faltan datos reales y plano ArcMap/QGIS.
5. **Navegador:** falta prueba visual interactiva con datos confirmados.

## Reglas que no se rompen

- Raw principal **inmutable**: SHA-256 `c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6`. El Vallecito: `892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a`.
- **Cercanía o contención espacial ≠ pertenencia UAGRM.** No publicar candidatos como confirmados.
- Solo `confirmado` con **evidencia + fecha + revisor**; las revisiones humanas nunca se sobrescriben.
- **No inventar** geometrías, superficies, capacidades, materiales ni accesos.
- **Fail-closed:** sin esquema propio instalado, `503 SCHEMA_PENDING`; nunca éxito vacío.
- **Solo lectura** en la web pública; sin escrituras, login, reservas ni rutas.
- **No** secretos en repo/logs; **no** commit/push/DDL/importación remota sin autorización.

## Próximo paso recomendado

1. Reunir evidencia verificable de las 15 instalaciones; actualizar `review_manifest.json` con `review.py` y volver a correr `classify → transform → import_data` (dry-run).
2. Con autorización expresa: instalar `001`/`002` en Supabase, ejecutar `--execute`, comprobar `schema: "ready"` y validar `DATA_SOURCE=postgis`.
3. Digitalizar accesos/senderos reales y preparar exportación + plano final.

## Dónde mirar

- Tareas y criterios: `Docs/ESPECIFICACIONES.md`.
- Reglas técnicas: `AGENTS.md`.
- Estado detallado: `Docs/ESTADO_IMPLEMENTACION.md` y `Docs/PENDIENTES_ENTREGA.md`.
- Datos: `GIS/data/review/review_manifest.json`, `GIS/data/processed/spatial_selection_report.json`, `GIS/data/review/digitized/osm_reconciliation_report.md`.
- Esquema SQL: `Database/migrations/001_sig_deportivo_schema.sql` y `002_seed_catalogos.sql`.

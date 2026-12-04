# Especificaciones y tareas pendientes — SIG Deportivo UAGRM (Grupo 18)

**Última actualización:** 2026-12-04
**Rama de trabajo:** `sebas`
**Documento canónico de tareas:** este archivo
**Documentos relacionados:** `AGENTS.md`, `MEMORIA.md`, `Docs/ESTADO_IMPLEMENTACION.md`, `Docs/PENDIENTES_ENTREGA.md`, `Docs/REQUISITOS_SIG.md`

> Este documento describe **lo que falta por hacer**, con criterios de aceptación verificables. No afirma que las tareas estén terminadas. El estado debe actualizarse con evidencia real (comandos ejecutados, capturas, consultas, archivos generados).

## 0. Línea base verificable

| Indicador | Valor actual | Fuente |
|---|---:|---|
| Elementos OSM raw principales | 515 (507 Polygon, 7 Point, 1 LineString) | `GIS/data/processed/validation_report.json` |
| Extracción El Vallecito | 19 | `GIS/data/raw/vallecito/` |
| Total deduplicado | 534 | `GIS/data/processed/spatial_selection_report.json` |
| Límites universitarios candidatos | 3 (no oficiales) | `GIS/data/raw/boundaries/` |
| Candidatos espaciales totales | 26 (13 contenido, 0 intersectado, 13 cercano ≤ 150 m) | `spatial_selection_report.json` |
| Candidatos Campus/CU | 21 (11 contenido + 10 cercano) | `spatial_candidates_review.csv` |
| Candidatos El Vallecito | 5 (2 contenido + 3 cercano) | `spatial_candidates_review.csv` |
| Confirmados con evidencia | **0** | `review_manifest.json` |
| Descartados | **0** | `review_manifest.json` |
| Instalaciones digitalizadas (pendientes) | 15 (13 `area` + 2 `edificio`) | `review_manifest.json`, `GIS/data/review/digitized/campus_modulos_15_informe.md` |
| Tablas del esquema propio en Supabase | **0** | `Database/DIAGNOSTICO_SCHEMA_PENDIENTE.md` |
| Estado API de datos | `503 SCHEMA_PENDING` | `GET /api/health/db` |

**Aclaración obligatoria:** el resumen del proyecto menciona “21 posibles instalaciones deportivas: 11 dentro y 10 cercanas”. Ese número corresponde **solo a Campus/CU**. El total real de candidatos es **26**, porque incluye **5 de El Vallecito**. No confundir ambos números en la documentación ni en la exposición.

## 1. Prioridades y estados

- **P0:** obligatorio para una entrega defendible. Bloquea la entrega.
- **P1:** necesario para calidad/validación final; puede ejecutarse después de P0.
- **P2:** mejora opcional si hay tiempo.

Estados permitidos: `pendiente`, `en curso`, `bloqueado`, `hecho`, `descartado`.

## 2. Resumen de tareas

| ID | Prioridad | Tarea | Depende de | Estado |
|---|---|---|---|---|
| E1 | P0 | Diseñar, versionar e instalar el esquema propio PostGIS con geometría real por capa, compatible con ArcGIS | Definición de geometrías/atributos + autorización | SQL validado e idempotente en PostGIS 16 local; falta instalación autorizada en Supabase |
| E2 | P0 | Verificar pertenencia de las 15 instalaciones digitalizadas (Campus/CU) con evidencia | Acceso a campo/fuentes UAGRM | 15 digitalizadas; falta evidencia |
| E3 | P0 | Completar perímetros y digitalizar accesos/senderos | E2 parcial + QGIS/ArcMap | 15 perímetros listos; accesos/senderos pendientes |
| E4 | P0 | Implementar importación transaccional `--execute` | E1 + E3 | implementado y probado en PostGIS local; falta ejecución remota autorizada |
| E5 | P0 | Validar integración real en `DATA_SOURCE=postgis` y navegador | E1 + E4 | pendiente |
| E6 | P0 | Exportación académica definitiva y plano ArcMap/QGIS | E3 + E5 | pendiente |
| E7 | P0 | Pruebas finales, ensayo de exposición y respaldo | E5 + E6 | pendiente |
| E8 | P1/P2 | Consistencia documental, licencias, accesibilidad y calidad | E7 | pendiente |

---

## E1 — Esquema propio PostGIS compatible con ArcGIS

**Objetivo:** diseñar, versionar e instalar el esquema de datos propio del Grupo 18, sin depender del SQL del Grupo 2, para dejar de operar en `SCHEMA_PENDING`.

**Decisión de geometría (corrección 2026-12-04):** se usa un **modelo mixto** en `EPSG:4326`:
- `sede`, `area` y `edificio` → `MultiPolygon`.
- `punto_interes` → `Point` (entradas, extintores, servicios, seguridad).
- `via` → `LineString` (senderos, aceras, pasillos y vías internas).

**No se convierten puntos o líneas en polígonos mediante buffers, anchos supuestos u otras geometrías inventadas.** Cada capa conserva la geometría real que exige el enunciado; si no hay dato real, la capa queda vacía.

**Pasos**

1. Definir tablas y atributos propios:
   - `sede` (polígono del recinto), `unidad` (facultad/administración, sin geometría).
   - `area` (canchas, pistas, piscinas), `edificio` (coliseos, gimnasios), `punto_interes` (entradas, servicios), `via` (senderos y accesos), `foto`.
   - Catálogos: `tipo_area`, `tipo_punto`, `tipo_via`, `deporte`.
   - Control: versión de esquema, auditoría y procedencia/evidencia.
2. Definir tipos geométricos y restricciones:
   - `sede.geom`, `area.geom`, `edificio.geom`: `geometry(MultiPolygon, 4326)`, válido y no vacío (en `sede` se permite `NULL` hasta verificar el recinto).
   - `punto_interes.geom`: `geometry(Point, 4326)`.
   - `via.geom`: `geometry(LineString, 4326)`; `longitud_m` se calcula con geodésica WGS84 en el pipeline.
   - Índices GiST, `codigo` único por capa, FK por `codigo`.
3. Crear migraciones versionadas en `Database/migrations/`:
   - `001_sig_deportivo_schema.sql`: tablas, índices, restricciones, triggers y vistas (`v_leyenda`, `v_mapa`, `v_control_calidad`).
   - `002_seed_catalogos.sql`: catálogos de tipos, deportes y sedes iniciales.
4. Alinear `Backend/app/modules/*/repository.py` y los esquemas Pydantic con el esquema propio; retirar la dependencia de nombres/columnas del modelo del Grupo 2.
5. Validar primero en un PostGIS local/staging si está disponible; luego instalar en Supabase con autorización expresa.
6. Definir roles:
   - rol de **solo lectura** para el Backend;
   - rol separado con **escritura controlada** para el importador GIS.
7. Comprobar `GET /api/health/db`: `schema: "ready"`, `postgis: true`, `missing_tables: []`.
8. Probar endpoints de lectura (`/api/areas`, `/api/edificios`, `/api/puntos-interes`, `/api/vias`, `/api/sedes`, `/api/catalogos`, `/api/leyenda`, `/api/mapa/geojson`) con datos de prueba o vacíos legítimos.

**Criterios de aceptación**

- [x] Esquema propio versionado en el repositorio.
- [x] SQL validado dos veces en un PostGIS 16 local (idempotente) con catálogos y vistas.
- [ ] Tablas, catálogos, índices y vistas creados en Supabase con autorización.
- [x] Geometrías mixtas declaradas: `MultiPolygon` para áreas/edificios, `Point` para puntos y `LineString` para vías.
- [ ] `/api/health/db` → `schema: "ready"` en Supabase.
- [ ] Endpoints de datos dejan de devolver `503 SCHEMA_PENDING` en Supabase.
- [ ] Roles de lectura/escritura separados y documentados.
- [x] Repositorios del Backend alineados con el esquema propio (incluye `sports` desde `area_deporte`).

**Riesgos:** cambiar el esquema después de cargar datos exige migraciones y reprocesos. Definir primero tablas, códigos y catálogos; no mezclar candidatos pendientes con datos confirmados. El modelo mixto conserva puntos y líneas reales; no rellenar capas vacías con buffers.

---

## E2 — Verificación de pertenencia de las instalaciones digitalizadas (Campus/CU)

**Objetivo:** decidir, con evidencia, qué instalaciones digitalizadas son realmente UAGRM y cuáles se descartan.

**Regla central:** la selección espacial **no confirma propiedad**. Una instalación digitalizada sobre imagen satelital sigue siendo `pendiente` hasta tener evidencia verificable.

**Alcance 2026-12-03:** el Grupo 18 entregó **15 instalaciones** de Campus/CU y declara que el conjunto es completo y pertenece a la UAGRM. El Vallecito queda **diferido**. Los 26 candidatos OSM se conservan como referencia de auditoría, no como lista obligatoria de digitalización.

**Procedimiento**

1. Revisar cada registro de `GIS/data/review/digitized/campus_modulos_15.geojson`; usar `spatial_candidates_review.csv` solo como referencia OSM.
2. Buscar evidencia: acta, resolución, plano institucional, foto de campo, cartel, documento de la facultad/unidad, verificación presencial.
3. Registrar en `review_manifest.json` mediante `scripts/review.py set` o `import-csv`:
   - `status`: `confirmado` o `descartado`;
   - `evidence`: descripción verificable;
   - `verified_at`: fecha `YYYY-MM-DD`;
   - `reviewer`: identificador interno;
   - `notes`: motivo de descarte o aclaración;
   - atributos verificados (nombre, sede, tipo, material, acceso, uso).
4. Para los confirmados que provienen de un punto, digitalizar el polígono real (ver E3) y conservar `osm_origin`.
5. Reconciliar conteos: 534 OSM = 508 exteriores + 26 candidatos de referencia; de Campus/CU se digitalizaron **15 instalaciones** (13 `area` + 2 `edificio`). Cada una debe terminar en `confirmado` o `descartado`; El Vallecito queda documentado como diferido.

**Casos prioritarios**

| Caso | Qué revisar | Decisión esperada |
|---|---|---|
| `way/310141580` *Cancha Municipal* | `operator=gobierno`, `operator:type=government`, `name=Cancha Municipal`, `building=unknown`; el Grupo 18 lo identifica como *Polideportivo Facultad de Derecho* | Resolver la contradicción con foto/acta/documento antes de confirmar |
| `node/4062511758` *Estadio Universitario* + `way/250692718` | El polígono cubre el punto; `operator=UAGRM`, `university=yes`, `source=survey` | Decidir si son la misma entidad o complejo + cancha; conservar ambos IDs |
| `way/1210825968` y `way/1210825969` | Polígonos paralelos, misma área, 9.61 m de separación, 0 m² de intersección | Son dos canchas distintas; verificar si ambas son UAGRM |
| `way/310183794` y `way/315893186` | `access=customers` | Verificar administración y acceso real |
| `way/403957510`, `way/403957511`, `way/403957514` | Fuera de CU (36.96–69.42 m), posible complejo privado | Verificar pertenencia antes de confirmar |
| 6 piscinas `way/1361963593`, `1362027509`, `1362027510`, `1362027511`, `1362027512`, `1363832285` | 10.51–56.34 m², 30.44–142.81 m fuera de CU | Probables piscinas residenciales; descartar con registro si no son UAGRM |
| 5 candidatos El Vallecito | `way/490056682`, `1098340800`, `1371898120`, `1371898121`, `1371898122` | Verificar sede, uso y pertenencia; `1098340800` es `sports_centre` con `building=yes` |
| `way/576077688`, `1210825959`, `1210826005`, `250729700`, `410580331` | Canchas dentro/cerca de CU/Campus | Verificar nombre, uso y administración |

**Criterios de aceptación**

- [ ] Las 15 instalaciones digitalizadas de Campus/CU tienen estado final (`confirmado` o `descartado`), sin pendientes.
- [ ] Todo `confirmado` tiene evidencia, fecha, revisor y geometría válida.
- [ ] Todo `descartado` tiene motivo registrado.
- [ ] El Vallecito queda documentado como fuera de alcance temporal.
- [ ] Conteos reconciliados y documentados.
- [ ] Al menos una instalación real confirmada (idealmente varias) para probar el flujo completo.

**Riesgos:** sin acceso a campo o fuentes institucionales, no se puede cerrar E2. Reducir cobertura exige acuerdo académico; no inventar evidencia.

---

## E3 — Digitalización de perímetros, coliseos, accesos y senderos

**Objetivo:** completar la geometría real de las instalaciones confirmadas y de la infraestructura deportiva asociada.

**Estado 2026-12-04:** 15 perímetros de Campus/CU digitalizados en Google Earth Pro e importados como `pendiente` (13 `area` + 2 `edificio`, `MultiPolygon` válidos; 0 confirmados). Faltan accesos/senderos con geometría real y la evidencia para confirmar. La reconciliación con OSM está en `GIS/data/review/digitized/osm_reconciliation_report.md`.

**Alcance mínimo**

- **`area`:** canchas abiertas, pistas, piscinas, canchas múltiples; `MultiPolygon` válido.
- **`edificio`:** coliseos, gimnasios y centros deportivos techados; `MultiPolygon`; `uso=deportivo`.
- **`punto_interes`:** entradas, rampas, gradas, sanitarios, bebederos, extintores y salidas de emergencia; `Point` con coordenada real. No se inventan superficies para puntos.
- **`via`:** senderos peatonales, accesos vehiculares y vías internas reales; `LineString` con el eje real y `longitud_m` geodésica. No convertir una pista deportiva en sendero ni inventar un ancho/buffer.

**Procedimiento**

1. Digitalizar en Google Earth Pro, QGIS o ArcMap en `EPSG:4326`, con imagen satelital/levantamiento autorizado.
2. Guardar en `GIS/data/review/digitized/` como GeoJSON UTF-8.
3. Usar la plantilla `GIS/data/review/plantilla_digitalizacion_grupo18.csv` y la guía `GIS/data/review/GUIA_DIGITALIZACION_MANUAL.md`.
4. Asignar códigos únicos (`CU-CANCHA01`, `CU-COL01`, `CU-ENT01`, `CU-V001`, etc.) y `grupo_id=18`.
5. Validar: geometría no vacía, tipo correcto, sin autointersecciones, anillos cerrados, coordenadas dentro de rango, sin duplicados.
6. Incorporar con `scripts/review.py set` o `import-geojson`; no editar `review_manifest.json` a mano salvo necesidad documentada.
7. Ejecutar `classify.py` y `transform.py`; verificar que `confirmed.geojson` y `transformed_confirmed.geojson` contienen lo esperado.
8. Calcular superficie/longitud solo sobre confirmados y con método documentado (`ST_Area(geom::geography)` o WGS84 Geod). Comparar con cálculo independiente en SIG.

**Criterios de aceptación**

- [ ] Geometrías confirmadas en `EPSG:4326`, válidas y del tipo correcto por capa (`MultiPolygon`, `Point` o `LineString`).
- [ ] Códigos únicos y estables; `grupo_id=18`.
- [ ] Atributos verificados (nombre, sede, tipo, material, acceso, uso, evidencia, fecha).
- [ ] `Polygon → MultiPolygon` preserva agujeros.
- [ ] No hay superficies inventadas ni puntos/líneas convertidos en áreas sin perímetro real.
- [ ] `review_manifest.json` actualizado y `classify.py` preserva las revisiones.
- [ ] `import_data.py` (dry-run) reporta registros elegibles sin errores.

**Riesgos:** la falta de imágenes/levantamiento actualizado puede impedir digitalizar con precisión. Documentar la fuente y la fecha; no aproximar sin declararlo.

---

## E4 — Importación transaccional `--execute`

**Objetivo:** cargar los registros confirmados en el esquema propio de forma segura, idempotente y trazable.

**Implementación requerida en `GIS/scripts/import_data.py`**

1. Leer `transformed_confirmed.geojson` (solo confirmados).
2. Validar contra el esquema real: tablas, columnas, tipos y restricciones.
3. Abrir una transacción (`engine.begin()`); cualquier error → **rollback total**.
4. Resolver FKs por `codigo` (no por IDs numéricos): `sede`, `tipo_area`, `tipo_punto`, `tipo_via`, `unidad`, `edificio`.
5. Hacer **upsert idempotente por `codigo`** en `area`, `edificio`, `punto_interes`, `via`.
6. Fijar `grupo_id=18`, auditoría y fecha de verificación.
7. Convertir geometría con `ST_GeomFromGeoJSON`/`ST_SetSRID`; validar `ST_IsValid`; calcular `area_m2`/`longitud_m` en metros.
8. Persistir procedencia/evidencia de forma atómica (manifiesto o tabla según contrato).
9. Registrar un resumen de la importación (filas por capa, errores, códigos) sin secretos.
10. Mantener `--execute` bloqueado si falta esquema o autorización; el mensaje debe ser explícito. La implementación exige `DATABASE_URL` y `SIG_ALLOW_DB_WRITE=1`, y falla antes de abrir transacción si el dry-run tiene errores.

**Estado 2026-12-04:** implementado en `GIS/scripts/import_data.py` y probado contra un PostGIS 16 local: dos ejecuciones idempotentes (4 filas por capa), `area_deporte` con deportes, `longitud_m` en vías, rollback total ante FK inexistente y registro en `carga`. La ejecución contra Supabase sigue bloqueada por falta de autorización.

**Pruebas obligatorias**

- [ ] Importar dos veces el mismo archivo → sin duplicados (idempotencia).
- [ ] Error a mitad de lote → rollback y base sin cambios parciales.
- [ ] Geometría inválida o código repetido → rechazo claro.
- [ ] FK inexistente → error controlado.
- [ ] Registros con `grupo_id != 18` → rechazo.
- [ ] Conteos en base = conteos del archivo confirmado.
- [ ] Exportación posterior coincide con lo importado.

**Criterios de aceptación**

- [x] `--execute` implementado y probado en PostGIS local (sin escritura remota).
- [x] Importación idempotente y transaccional (rollback verificado).
- [x] Solo datos confirmados; nunca candidatos pendientes.
- [x] Procedencia y evidencia conservadas en `carga` y en las tablas.
- [x] Sin secretos en logs (solo se usa `DATABASE_URL` del entorno).
- [ ] Ejecución contra Supabase con autorización expresa.

**Riesgos:** el esquema propio puede cambiar durante el diseño; no ejecutar cargas reales hasta congelar tablas y catálogos. La escritura remota requiere autorización expresa y rol adecuado.

---

## E5 — Validación real en `DATA_SOURCE=postgis` y navegador

**Objetivo:** demostrar que la aplicación funciona de punta a punta con datos confirmados en Supabase.

**Pasos**

1. Configurar `DATABASE_URL` con TLS y rol de solo lectura; `DATA_SOURCE=postgis`.
2. `docker compose up -d --build`; verificar `frontend` y `backend` saludables.
3. `GET /api/health`, `/api/health/db`, `/api/mapa/geojson`, `/api/areas`, `/api/edificios`, `/api/puntos-interes`, `/api/vias`, `/api/sedes`, `/api/catalogos`, `/api/leyenda`.
4. Abrir `http://localhost:5173` en navegador real.
5. Verificar:
   - [ ] Las 4 capas cargan datos confirmados.
   - [ ] No aparecen candidatos pendientes ni límites candidatos en modo `postgis`.
   - [ ] MultiPolygon y huecos se dibujan correctamente.
   - [ ] Búsqueda ES/EN (fútbol/soccer, básquet/basketball, etc.).
   - [ ] Filtros por sede, deporte, categoría, capa y estado.
   - [ ] Tabla y ficha sincronizadas con el mapa.
   - [ ] Superficie y longitud mostradas con unidades correctas.
   - [ ] Enlace a OpenStreetMap y atribución visibles.
   - [ ] Manejo de errores de red/teselas y estados vacíos.
   - [ ] Vista móvil/responsive.
6. Probar casos límite: búsqueda sin resultados, filtros incompatibles, caracteres especiales, desconexión de base.
7. Registrar capturas y resultados.

**Criterios de aceptación**

- [ ] Ningún endpoint de datos devuelve `503` con el esquema listo.
- [ ] La web muestra solo datos confirmados en modo definitivo.
- [ ] Checklist de navegador completado en escritorio y móvil.
- [ ] Sin secretos expuestos en bundle, logs o respuestas.

---

## E6 — Exportación académica definitiva y plano final

**Objetivo:** generar el paquete interoperable y el plano cartográfico exigido.

**Pasos**

1. Con registros confirmados, ejecutar:
   ```powershell
   docker compose run --rm gis python scripts/classify.py
   docker compose run --rm gis python scripts/transform.py
   docker compose run --rm gis python scripts/import_data.py
   docker compose run --rm gis python scripts/export_data.py --layer all --format all
   ```
2. Verificar en `GIS/cartography/exports/`:
   - [ ] `areas`, `edificios`, `puntos_interes`, `vias` en GeoJSON, CSV y Shapefile.
   - [ ] Shapefile con `.shp`, `.shx`, `.dbf`, `.prj`, `.cpg`; campos ≤ 10 caracteres.
   - [ ] `export_provenance.json` con SHA-256, evidencia y transformaciones.
   - [ ] CRS `EPSG:4326`; codificación UTF-8.
3. Elaborar el plano en ArcMap 10.8 (o QGIS) siguiendo `GIS/cartography/GUIA_PLANO_FINAL.md`, con los 9 elementos obligatorios:
   - [ ] Título.
   - [ ] Mapa principal.
   - [ ] Leyenda coherente.
   - [ ] Escala gráfica y numérica.
   - [ ] Norte.
   - [ ] Fuente de datos y atribución OSM (ODbL).
   - [ ] Tabla de infraestructura vinculada por `CODIGO`.
   - [ ] Identificación UAGRM / INF442-SA / Grupo 18.
   - [ ] Fecha real de elaboración.
4. Comparar plano, tabla, web y base: mismos códigos, nombres, tipos y superficies.
5. Exportar el plano a PDF/imagen y guardar respaldo.

**Criterios de aceptación**

- [ ] Exportaciones completas y no vacías.
- [ ] Plano final con todos los elementos y tabla coherente.
- [ ] Superficies reproducibles y documentadas.
- [ ] Atribución ODbL y licencias conservadas.

---

## E7 — Pruebas finales, ensayo y respaldo

**Pasos**

1. Ejecutar:
   ```powershell
   docker compose config --quiet
   docker compose run --rm backend python -m pytest -q
   docker compose run --rm gis python -m pytest -q
   docker build --target build -t sig-deportivo-frontend-test ./Frontend
   docker run --rm sig-deportivo-frontend-test npm test
   ```
2. Verificar build limpio y arranque desde cero (`docker compose up -d --build`).
3. Ensayar la exposición: abrir web, buscar una instalación real, aplicar filtros, abrir ficha, mostrar superficie, explicar capas, mostrar exportaciones y plano.
4. Preparar respaldo: plano PDF, GeoJSON/CSV/Shapefile, capturas, presentación y, si es posible, video corto.
5. Congelar cambios y actualizar `README.md`, `Docs/ESTADO_IMPLEMENTACION.md`, `Docs/PENDIENTES_ENTREGA.md` y `MEMORIA.md`.

**Criterios de aceptación**

- [ ] Suites Backend/GIS/Frontend en verde (o incidencias documentadas).
- [ ] Build y arranque reproducibles.
- [ ] Ensayo cronometrado completado.
- [ ] Respaldo disponible en más de un lugar.
- [ ] Documentación y memoria actualizadas.

---

## E8 — Consistencia documental y calidad (P1/P2)

- [ ] Unificar la cifra de candidatos: **21 Campus/CU + 5 El Vallecito = 26** en README, docs, memoria y presentación.
- [ ] Actualizar conteos de confirmados/descartados en todos los documentos.
- [ ] Revisar enlaces y comandos obsoletos.
- [ ] Verificar licencias (`LICENSES/`, `THIRD_PARTY_NOTICES.md`) y atribución OSM.
- [ ] Revisar que `.env`, tokens y `DATABASE_URL` no estén en el repo ni en logs.
- [ ] Probar accesibilidad básica: contraste, foco, navegación por teclado, textos alternativos.
- [ ] Revisar rendimiento del mapa con el volumen real de datos.
- [ ] Evaluar ampliación de catálogo para tenis/pádel/raquetbol según el esquema propio; no reclasificar arbitrariamente.
- [ ] Completar atributos faltantes (nombre, deporte, superficie, acceso) solo con evidencia.

---

## 3. Orden recomendado y estimación

| Orden | Tarea | Estimación indicativa |
|---|---|---:|
| 1 | E1 — Esquema propio | 3–4 h de diseño/instalación (sin dependencia externa) |
| 2 | E2 — Verificación de campo | 6–8 h (puede ampliarse) |
| 3 | E3 — Digitalización | 6–8 h |
| 4 | E4 — `--execute` | 1.5–2 h |
| 5 | E5 — PostGIS + navegador | 1–1.5 h |
| 6 | E6 — Exportación + plano | 2–3 h |
| 7 | E7 — Pruebas/ensayo/respaldo | 1–2 h |

Las estimaciones son orientativas, no mediciones. La verificación de campo es el mayor riesgo de plazo.

## 4. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Cambios de esquema durante la carga | Bloquea E1/E4/E5 | Congelar tablas/catálogos antes de cargar; versionar migraciones |
| Definición de geometrías incompleta | Datos mal modelados | Modelo mixto por capa; exigir geometría real y no inventar buffers |
| Sin acceso a campo/fuentes | Bloquea E2/E3 | Usar fuentes institucionales; documentar cobertura y limitaciones |
| Geometrías imprecisas | Datos no defendibles | Validar, comparar con imagen/levantamiento y registrar fuente |
| Esquema real difiere del asumido | API/importador fallan | Revisar SQL antes de codificar; adaptar con pruebas |
| Falta de tiempo | Entrega incompleta | Priorizar P0; reducir cobertura declarada con acuerdo, no inventar |
| Docker/red no disponibles | No se puede validar | Documentar bloqueo; usar análisis estático y datos ya generados |

## 5. Fuera de alcance (no hacer sin acuerdo)

- Escrituras públicas, autenticación/login, reservas de canchas, pagos.
- Rutas peatonales/vehiculares con pgRouting o app de navegación.
- PWA, notificaciones, IA, microservicios, Kubernetes.
- Publicar candidatos OSM como instalaciones UAGRM sin evidencia.
- Reparar geometrías o inventar superficies/atributos para “completar” datos.

## 6. Definition of done de la entrega

La entrega se considera defendible cuando:

1. El esquema propio está instalado y `/api/health/db` reporta `ready`.
2. Existe al menos una instalación UAGRM confirmada con evidencia, geometría válida y superficie calculada.
3. Los 26 candidatos tienen decisión final y los conteos reconcilian.
4. La importación `--execute` es transaccional, idempotente y probada.
5. La web funciona en `postgis` sin mostrar candidatos pendientes.
6. Las exportaciones y el plano final están completos y coinciden con la base.
7. Las pruebas pasan y el ensayo de exposición está hecho.
8. `README.md`, `Docs/ESTADO_IMPLEMENTACION.md`, `Docs/PENDIENTES_ENTREGA.md` y `MEMORIA.md` reflejan el estado real.

## 7. Registro de avance

> Agregar aquí solo hitos verificables, con fecha y evidencia. No marcar tareas como hechas sin prueba.

| Fecha | Hito | Evidencia |
|---|---|---|
| 2026-12-03 | Documento de especificaciones creado | Este archivo |
| 2026-12-04 | Modelo mixto, SQL validado en PostGIS 16 local, `--execute` probado, reconciliación OSM y pruebas en verde | `GIS/tests` 13 passed; Backend 7 passed; Frontend 6 passed; `osm_reconciliation_report.md` |

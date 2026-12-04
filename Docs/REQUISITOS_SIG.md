# Requisitos SIG - grupo 18

> **Nota (2026-12-03):** el proyecto adopta un **esquema propio compatible con ArcGIS**; no se espera el SQL del Grupo 2. Este documento se conserva como referencia de requisitos académicos y del modelo propuesto.

Auditoría: 2026-12-02. Fuentes: texto completo de `Referencias/PROYECTO DE SIG 2026.pdf` y `Referencias/Diseno-BD-SIG-UAGRM.docx` (incluidas sus tablas). No existe una rúbrica de calificación en los archivos entregados; este documento no garantiza una nota.

## Obligaciones y procedencia

| Requisito | Fuente y alcance | Evidencia de aceptación propuesta |
|---|---|---|
| Plano geográfico y aplicación web de infraestructura UAGRM | PDF, proyecto general | Plano entregable y aplicación navegable |
| Campos deportivos | PDF, punto 18 | Inventario de instalaciones con pertenencia documentada |
| Puntos: entradas, extintores, servicios; líneas: senderos y vías; polígonos: edificios, canchas, jardines | PDF, capas generales | Capas pertinentes del sector deportivo, sin inventar infraestructura |
| Digitalización, edición de atributos, superficies y clasificación | PDF, operaciones explícitas | Demostrar edición en SIG de escritorio, clasificación y superficies reproducibles |
| Plano con leyenda y tabla de infraestructura | PDF, producto final | Plano exportado, leyenda coherente y tabla vinculada por código |
| Información al apuntar celular y rutas con servicios de seguridad | PDF, puntos 21 y 22 | Temas asignados a otros grupos; aportar datos compatibles, no asumir que grupo 18 deba construir ambas apps |
| Integración de los 22 grupos | Atribuida al ingeniero por el DOCX | Intercambio por códigos, geometrías y autoría; confirmar contrato común |

El PDF enumera también 18 facultades. No asigna explícitamente al grupo 18 una única facultad ni limita sus canchas a un campus. Delimitar cobertura real y declarar sectores pendientes, sin confundir el número del tema con la lista de facultades.

## Propuesta común, distinta de la obligación del docente

El DOCX se identifica como propuesta v1.0 de Rectorado (2), 19-11-2026. Recomienda PostgreSQL/PostGIS en Supabase, React/Vite/TypeScript, PWA, Leaflet o MapLibre, ArcMap 10.8, SW Maps, pgRouting y publicación HTTPS. No convierte FastAPI, Docker, Tailwind, PWA ni pgRouting en requisitos explícitos del PDF. Adoptar sus convenciones de integración; no afirmar que sus triggers o funciones existen en nuestra base.

## Modelo y relaciones

Todas las entidades de datos llevan autoría `grupo_id` (18 para nuestros levantamientos), auditoría `creado_en`, `actualizado_en` y fecha de verificación donde corresponda. Clave entera local más `codigo` único: al integrar, resolver FK por código, nunca por coincidencia de ids numéricos.

> **Nota de alcance (corrección 2026-12-04):** la tabla siguiente describe la propuesta común de referencia. El esquema propio del Grupo 18 usa un **modelo mixto**: `MultiPolygon` en `sede`/`area`/`edificio`, `Point` en `punto_interes` y `LineString` en `via`. No se convierten puntos/líneas con buffers inventados. Ver `Database/migrations/001_sig_deportivo_schema.sql`.

| Tabla | Geometría y relaciones | Uso grupo 18 |
|---|---|---|
| grupo | id smallint 1-22; codigo, tema, contacto opcional | Autoría; no integrantes públicos |
| sede | MultiPolygon nullable; codigo, nombre, tipo, municipio, direccion, area_m2 | Base territorial confirmada |
| edificio | MultiPolygon nullable; centro Point derivado; sede_id obligatorio; uso, pisos, ascensor, alias | Coliseos y gimnasios techados, uso deportivo |
| unidad | Sin geometría; padre_id autorreferente; nombre, sigla, tipo, servicios, contactos institucionales | Facultad responsable si se conoce; una cancha no es unidad |
| tipo_ambiente, tipo_punto, tipo_area, tipo_via | codigo, nombre, categoria, color, icono, orden, descripcion | Catálogos de clasificación y leyenda |
| ambiente | Point obligatorio; tipo_ambiente_id; unidad_id y edificio_id opcionales; sede_id, piso, referencia, horario | Lugares de servicio deportivo cuando corresponda |
| punto_interes | Point obligatorio; tipo_punto_id; edificio_id/sede_id; accesible, nota, atributos extintor | Entradas y servicios verificados |
| area | MultiPolygon obligatorio válido; tipo_area_id, sede_id, unidad_id opcional; material, capacidad, acceso, nota, area_m2 | Tabla principal de canchas abiertas |
| via | LineString; tipo_via_id, sede_id, origen/destino a via_nodo; superficie, techado, accesible, longitud_m | Senderos reales de acceso |
| via_nodo | Nodos de red derivados de vías | Compatibilidad grupo 22; no construir ruta ficticia |
| foto | Exactamente una FK a edificio/ambiente/punto_interes/area; ruta única, tipo, principal | Evidencia y ficha si disponible |

Tipos deportivos propuestos: CANCHA_FUTBOL, CANCHA_MULTIPLE, PISTA_ATLETISMO, PISCINA; categoría deportivo, color #1A7F37. Tenis/pádel requieren acordar ampliación de catálogo, no reclasificar arbitrariamente. `capacidad` se ejemplifica para estacionamientos: no inferir capacidad de espectadores.

## Convenciones geográficas e integración

- Español, snake_case, singular; columna geom, EPSG:4326; GeoJSON longitud/latitud, Leaflet latitud/longitud al usar arrays de posiciones.
- En el esquema propio se usa geometría real por capa: `MultiPolygon` en áreas/edificios, `Point` en puntos de interés y `LineString` en vías. Áreas y perímetros se calculan en metros, no grados; las vías usan la longitud geodésica de su eje, sin inventar anchos.
- Códigos únicamente mayúsculas, números y guiones. area: SEDE-TIPO+número, por ejemplo CU-CANCHA01 es una convención, no un registro creado. Coordinar numeración para evitar colisiones entre grupos.
- CAMPUS y CU son sedes distintas en el DOCX. Sus límites y direcciones no están verificados por el documento.
- Intercambiar shapefiles/CSV de la plantilla, resolver códigos a ids; conservar CRS .prj y codificación. Campos de area: CODIGO, TIPO, NOMBRE, SEDE, UNIDAD, MATERIAL, CAPACIDAD, ACCESO, NOTA, VERIFICADO, GRUPO. Listas separadas con punto y coma; booleanos S/N; campos shapefile de hasta 10 caracteres.
- Senderos: snapping, cortar en cada cruce, entradas conectadas. No equiparar pista deportiva con sendero de circulación.
- Compartir códigos y datos, nunca credenciales. Proponer cambios a Rectorado (2) antes de alterar el contrato común.

El DOCX describe sede automática, tolerancia GPS de 10 m respecto al edificio, pisos hasta pisos-1, validación de polígonos, red reconstruida y fotos con dueño único. Describe v_leyenda, v_ambiente, v_punto_interes, buscar, ruta y vistas de control de desconexiones. El SQL completo referido no está entre los archivos de Proyecto: solicitarlo y revisarlo antes de afirmar compatibilidad funcional. La asignación espacial de sede ayuda a ubicar, pero no demuestra propiedad UAGRM.

## Mínimo defendible en dos días

Inventario comprobado, polígonos digitalizados, accesos y senderos reales del sector, edición y clasificación demostrables, superficie calculada, web con capas/fichas, leyenda y tabla, plano exportado y paquete interoperable. Búsqueda y filtros son prioridades de usabilidad propuestas, no texto literal del PDF. La edición puede demostrarse en ArcMap: un editor web no es requisito explícito. Autenticación y RLS corresponden al diseño común si hay escritura en línea; la web pública puede limitarse a lectura.

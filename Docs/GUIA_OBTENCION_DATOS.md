# Guía para obtener y cargar datos reales

> **Regla base:** no se publica ningún candidato OSM como instalación UAGRM sin evidencia verificable. La cercanía o la contención espacial no prueban pertenencia. Esta guía describe cómo conseguir datos reales; no autoriza DDL, importaciones remotas ni publicación.

## 1. Qué se necesita exactamente

Para la primera carga (Campus/CU + El Vallecito) se necesita, por cada instalación:

- **Geometría real** (EPSG:4326): `MultiPolygon` para cancha, coliseo o piscina; `Point` para entradas/servicios; `LineString` para accesos y senderos.
- **Código estable** (`CU-CANCHA01`, `CU-COL01`, `CU-ENT01`, `CU-V001`, etc.).
- **Nombre** y **tipo** (catálogo del esquema propio).
- **Sede** (`CAMPUS`, `CU`, `VALLECITO`).
- **Evidencia**: foto de campo, acta, documento institucional o plano oficial.
- **Fecha de verificación** y **revisor**.
- Atributos opcionales solo si están respaldados: material, capacidad, acceso, techado, deporte, superficie.

No se aceptan como confirmados:

- Puntos o líneas OSM convertidos “a ojo” en polígonos.
- Buffers o anchos inventados para accesos y senderos.
- Geometrías copiadas de mapas sin verificación de pertenencia.
- Superficies, capacidades o materiales deducidos sin fuente.

## 2. Opciones para conseguir los datos

### A. Fuente oficial UAGRM (la más fuerte)

Solicitar por escrito a las unidades que administran infraestructura y deporte:

- Dirección de Deportes / Bienestar Universitario.
- Secretaría de Infraestructura, Planificación o similar.
- Decanaturas de las facultades con instalaciones.
- Museo de Historia Natural (si aplica a un predio).
- Archivo o unidad de planos institucionales.

Pedir, según disponibilidad:

- Shapefiles, geodatabase, DWG/DXF, PDF georreferenciado o planos de planta.
- Listado de instalaciones deportivas con nombre oficial y ubicación.
- Autorización o criterio de uso de los datos para el trabajo académico.

**Ventaja:** resuelve pertenencia y nombres oficiales. **Límite:** puede tardar o no existir en formato digital.

### B. Levantamiento de campo (la más verificable)

Usar una de estas herramientas:

- **QField** (QGIS móvil) con un proyecto preparado.
- **ArcGIS Field Maps** o **ArcGIS Collector**.
- **GPS Essentials**, **Geo Tracker** u otra app GPS que exporte GPX/GeoJSON.
- Cámara con GPS o teléfono con ubicación activada.

Procedimiento por instalación:

1. Recorrer el perímetro real y cerrar el polígono.
2. Registrar código, nombre, tipo, sede y observaciones.
3. Tomar fotos del frente, accesos y detalles; anotar fecha y revisor.
4. Guardar el acta o consentimiento de la persona que autorizó el acceso.
5. Exportar a GeoJSON/GPKG y entregar junto con las fotos.

**Ventaja:** evidencia directa. **Límite:** requiere tiempo y acceso al predio.

### C. Digitalización sobre imagen satelital (complemento)

- ESRI World Imagery, Google Earth, Bing Maps u ortofoto municipal.
- Digitalizar el perímetro visible en QGIS/ArcGIS.
- Marcar el registro como **pendiente** hasta verificarlo en campo.
- No usar la imagen como prueba de propiedad; solo como apoyo geométrico.

**Ventaja:** rápida para perímetros visibles. **Límite:** no confirma pertenencia ni acceso.

### D. Fuentes municipales o departamentales (referencia)

- Gobierno Autónomo Municipal de Santa Cruz de la Sierra.
- IDE Santa Cruz / Infraestructura de Datos Espaciales.
- Gobierno Departamental.

Pueden aportar límites, manzanas, equipamientos o imágenes. **No sustituyen** la confirmación UAGRM.

### E. OpenStreetMap (solo referencia)

- Sirve para candidatos, nombres y geometrías base.
- La licencia ODbL exige atribución.
- Un `way` o `node` OSM **no** es prueba de que la instalación sea de la UAGRM.

## 3. Qué puedo hacer yo y qué debes hacer tú

### Puedo hacer

- Preparar la **solicitud formal** y el listado de datos a pedir.
- Crear la **plantilla de campo** (CSV/GeoJSON/QField) y el proyecto QGIS.
- Extraer y comparar candidatos OSM, límites e imágenes satelitales.
- Preparar el **importador** y validar geometrías, códigos y catálogos.
- Revisar que las geometrías sean válidas, estén en EPSG:4326 y sean polígonos.
- Documentar la procedencia y generar el manifiesto de evidencias.

### Debes hacer tú (o el grupo)

- Enviar la solicitud y dar seguimiento a las unidades UAGRM.
- Autorizar el acceso a predios y coordinar la visita de campo.
- Tomar fotos/actas y validar visualmente cada instalación.
- Entregar los archivos y decidir qué se publica.
- Autorizar cualquier instalación remota del esquema en Supabase.

## 4. Plantilla de solicitud oficial

> Asunto: Solicitud de información geoespacial — instalaciones deportivas UAGRM (Grupo 18, INF442-SA)
>
> Estimado/a [nombre]:
>
> Somos estudiantes de la materia Sistemas de Información Geográfica (INF442-SA), Grupo 18, de la UAGRM. Estamos elaborando un SIG académico de solo lectura sobre campos deportivos de la universidad.
>
> Solicitamos, si está disponible, la siguiente información:
>
> 1. Listado de instalaciones deportivas de la UAGRM (nombre oficial, sede, facultad/unidad responsable).
> 2. Planos, shapefiles, geodatabase, DWG/DXF o PDF georreferenciados de canchas, coliseos, piscinas y accesos.
> 3. Criterio o autorización para usar la información con fines académicos.
>
> Nos comprometemos a citar la fuente, no publicar datos sin verificación y mantener el carácter académico del trabajo. Podemos coordinar una visita breve para verificar perímetros y tomar fotografías.
>
> Quedamos atentos. Gracias.
>
> [Nombre], [celular], [correo], Grupo 18 — INF442-SA

## 5. Ficha mínima de campo

| Campo | Obligatorio | Ejemplo |
|---|---|---|
| `codigo` | Sí | `CU-CANCHA01` |
| `nombre` | Sí | `Cancha de fútbol N.º 1` |
| `capa` | Sí | `area`, `edificio`, `punto_interes`, `via` |
| `tipo` | Sí | `CANCHA_FUTBOL`, `ENTRADA`, `SENDERO` |
| `sede` | Sí | `CU` |
| `deporte` | No | `FUTBOL` |
| `material` | No | `cesped_sintetico` |
| `capacidad` | No | `22` |
| `acceso` | No | `publico`, `restringido`, `mixto` |
| `techado` | No | `true` / `false` |
| `area_m2` | No | calculado por PostGIS si hay polígono |
| `fuente` | Sí | `levantamiento_campo`, `plano_uagrm`, `osm` |
| `evidencia` | Sí para confirmar | `fotos/CU-CANCHA01_frente.jpg` |
| `verificado_en` | Sí para confirmar | `2026-12-10` |
| `revisor` | Sí para confirmar | `Nombre Apellido` |
| `nota` | No | observaciones |

## 6. Formato de entrega

Preferido:

```text
entrega_datos/
├── geometrias.gpkg          # o .geojson / .shp por capa
├── instalaciones.csv        # atributos y evidencia
├── fotos/
│   ├── CU-CANCHA01_frente.jpg
│   └── ...
├── actas/
│   └── acta_visita_2026-12-10.pdf
└── manifiesto.json          # archivo, hash, fecha, responsable
```

Requisitos técnicos:

- CRS **EPSG:4326**.
- Geometría correcta por capa (`MultiPolygon` en áreas/edificios, `Point` en puntos, `LineString` en vías); una fila por instalación.
- Sin geometrías vacías, autointersectadas o duplicadas por `codigo`.
- Fotos y actas referenciadas exactamente en `evidencia`.
- `fuente` explícita; si es OSM, indicar `osm_id` y mantener estado pendiente.

## 7. Flujo recomendado

1. Enviar la solicitud oficial y pedir una reunión breve.
2. Mientras responden, preparar el proyecto QField/QGIS y la plantilla.
3. Digitalizar perímetros candidatos sobre satélite, marcados como **pendiente**.
4. Visitar campo y completar evidencia; ajustar geometrías.
5. Entregar `geometrias.gpkg` + `instalaciones.csv` + fotos/actas.
6. Ejecutar validación GIS y revisar que no haya puntos/líneas convertidos sin huella real.
7. Cargar solo lo confirmado; exportar y armar el plano final.

## 8. Criterios de aceptación

- [ ] Cada registro confirmado tiene geometría poligonal válida y código único.
- [ ] Cada registro confirmado tiene evidencia, fecha y revisor.
- [ ] La sede y el tipo existen en los catálogos.
- [ ] No hay buffers, anchos ni superficies inventadas.
- [ ] Los candidatos OSM sin verificar siguen fuera de la capa publicada.
- [ ] El manifiesto permite reconstruir el origen de cada archivo.

## 9. Riesgos

| Riesgo | Efecto | Mitigación |
|---|---|---|
| No hay datos oficiales | Retrasa la carga | Campo + satélite, manteniendo estado pendiente |
| Se confunde cercanía con pertenencia | Publicación incorrecta | Evidencia obligatoria y revisión humana |
| Se convierten puntos/líneas en polígonos “a ojo” | Geometrías falsas | Exigir huella real; no buffers |
| Archivos sin CRS o con geometrías inválidas | Importación fallida | Validar antes de cargar; EPSG:4326 |
| Fotos sin ubicación/fecha | Evidencia débil | Ficha de campo y manifiesto |

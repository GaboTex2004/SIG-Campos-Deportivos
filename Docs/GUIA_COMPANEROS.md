# Guía de ejecución rápida para compañeros del Grupo 18

Esta guía permite a cualquier integrante del grupo clonar y ejecutar el **SIG Deportivo UAGRM** en Windows **sin instalar Node.js, Python, FastAPI, GeoPandas ni PostgreSQL** y **sin necesitar credenciales de Supabase ni los repositorios de `Referencias/`**.

## Requisitos únicos

1. **Git** instalado.
2. **Docker Desktop** instalado y abierto (motor Linux activo).
3. **Conexión a Internet** (solo para descargar las imágenes Docker la primera vez y cargar el mapa base de OpenStreetMap).

---

## Paso a paso en PowerShell

### 1. Clonar la rama `Antony`

```powershell
git clone -b Antony https://github.com/GaboTex2004/SIG-Campos-Deportivos.git
cd SIG-Campos-Deportivos
```

### 2. Crear el archivo `.env` desde `.env.example`

```powershell
Copy-Item .env.example .env
```

*(Si ya tienes un archivo `.env`, no lo sobrescribas.)*

### 3. Configurar el modo de trabajo local (`DATA_SOURCE=geojson`)

Abre `.env` (o edítalo con el Bloc de notas) y asegúrate de tener:

```env
DATABASE_URL=
DATA_SOURCE=geojson
BIND_HOST=127.0.0.1
APP_ENV=development
FRONTEND_PORT=5173
BACKEND_PORT=8000
LOG_LEVEL=info
```

> `DATABASE_URL` puede quedar **vacío**: el modo local funciona completamente sin credenciales de Supabase y solo escucha en `127.0.0.1` (tu propia computadora).

### 4. Levantar la aplicación con un único comando

```powershell
docker compose up -d --build
```

*(Opcional: también puedes ejecutar `.\iniciar-local.ps1`, que crea `.env` solo si no existe, no sobrescribe credenciales y levanta Docker en modo local.)*

Comprueba que ambos servicios estén saludables (`Up (healthy)`):

```powershell
docker compose ps
```

### 5. Abrir la aplicación en el navegador

Abre **`http://localhost:5173`**.

### 6. Visualizar los candidatos deportivos y límites universitarios

1. Verás el banner superior amarillo **`MODO DE TRABAJO LOCAL (GeoJSON)`**.
2. Los 3 límites universitarios candidatos (**CAMPUS**, **CU**, **VALLECITO**) aparecen en violeta discontinuo. Usa los botones **`CAMPUS`**, **`CU`**, **`VALLECITO`** o **`Ver todas`** para centrar el mapa en cada recinto.
3. La capa **`Candidatos pendientes`** comienza oculta por defecto para no confundirla con datos oficiales confirmados:
   - Haz clic en **`Candidatos pendientes (26)`** arriba del mapa para mostrarlos en color ámbar discontinuo, **o**
   - Escribe una búsqueda (por ejemplo `fútbol`, `básquet`, `vallecito`, `piscina`, `estadio`, `1210825968`) y la capa se activará automáticamente.
4. Haz clic en cualquier polígono del mapa o fila de la tabla para ver su **ficha técnica** (OSM ID, superficie preliminar, relación espacial, procedencia y enlace a OpenStreetMap).

### 7. Ejecutar herramientas GIS (bajo demanda)

Todos los archivos GeoJSON derivados necesarios ya están incluidos en el repositorio. Si quieres regenerarlos o registrar una revisión en campo:

```powershell
# Construir imagen GIS (solo la primera vez o tras cambios en scripts)
docker compose --profile tools build gis

# Validar raw, clasificar, transformar y ejecutar selección espacial
docker compose run --rm gis python scripts/validate.py
docker compose run --rm gis python scripts/classify.py
docker compose run --rm gis python scripts/transform.py
docker compose run --rm gis python scripts/spatial_select.py --buffer-m 150
docker compose run --rm gis python scripts/review.py prepare-qgis

# Ver instrucciones de digitalización manual de canchas verificadas:
# Abrir GIS/data/review/GUIA_DIGITALIZACION_MANUAL.md
```

### 8. Obtener cambios futuros del equipo y detener Docker

```powershell
# Traer últimos cambios de la rama Antony
git pull origin Antony
docker compose up -d --build

# Detener únicamente los contenedores de este proyecto
docker compose down
```

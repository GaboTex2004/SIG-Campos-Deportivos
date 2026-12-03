# Entrada de archivos de Google Earth

Deja aquí los KML/KMZ exportados desde Google Earth Pro y, si aplica, un `atributos.csv`.

Estructura recomendada:

```text
google_earth/
├── areas.kml
├── edificios.kml
├── puntos.kml
├── vias.kml
└── atributos.csv
```

Convención de nombres de Placemark:

- `CU-CANCHA01`, `CAMPUS-CANCHA01`, `VALLECITO-CANCHA01`
- `CU-COL01`
- `CU-ENT01`
- `CU-V001`
- Varias partes de una misma instalación: `CU-CANCHA01__1`, `CU-CANCHA01__2`.

En la Descripción del Placemark usa pares `clave=valor` separados por `;`:

```text
nombre=Cancha de fútbol 1; entity_type=area; tipo=CANCHA_FUTBOL; sede=CU; material=cesped_sintetico; acceso=publico; fuente=google_earth_satelite; nota=perímetro digitalizado sobre imagen; osm_origin=way/250692718; grupo_id=18
```

No marques nada como `confirmado`: la digitalización satelital entra como `pendiente`.

Ver la guía completa en `../../review/CHECKLIST_GOOGLE_EARTH.md`.

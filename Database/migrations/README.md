Aquí se versiona el esquema propio del Grupo 18. Orden de aplicación:

1. `001_sig_deportivo_schema.sql` — tablas, todas las capas como `MultiPolygon`, restricciones, índices, triggers y vistas.
2. `002_seed_catalogos.sql` — catálogos de tipos y sedes iniciales (sin geometrías).

No ejecutar DDL remoto sin autorización. Ver `../README.md` y `../../Docs/ESPECIFICACIONES.md`.

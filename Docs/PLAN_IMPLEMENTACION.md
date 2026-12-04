# Plan de implementación - dos días

> **Nota (2026-12-03):** este plan es histórico. La parte de “conseguir SQL común” quedó reemplazada por el diseño de un **esquema propio compatible con ArcGIS**; la lista vigente está en `Docs/ESPECIFICACIONES.md`.

Este plan no autoriza ni documenta implementación ya ejecutada. Supone 2 integrantes disponibles durante dos jornadas de 8-10 horas; 28-36 horas-persona incluyendo revisión y contingencia. Una sola persona tiene riesgo alto de incumplir. Repartir trabajo humano de datos/cartografía y aplicación tras acordar contrato; no esperar la interfaz para verificar terreno.

| Orden/fase | Prioridad, esfuerzo | Trabajo y prueba de aceptación |
|---|---|---|
| 1. Cerrar alcance y fuentes | P0, 2 h-persona | Conseguir SQL común y límites/evidencia UAGRM; acordar códigos y sectores. Aceptar solo inventario trazable y lista explícita de faltantes |
| 2. Verificación/digitalización | P0, 6-8 h | Campo/fuentes institucionales, polígonos de canchas, accesos, senderos; conservar OSM. Validación topológica, coordenadas, geometría por capa (`MultiPolygon`/`Point`/`LineString`), códigos únicos. Ningún punto recibe área inventada |
| 3. Esquema y carga | P0, 4-5 h | Revisar SQL común, catálogos/FK y cálculo geography; importación idempotente por código con trazabilidad. Prueba de rollback, duplicación de importación, nulos, geometría inválida y exportación/reimportación |
| 4. API | P0, 3-4 h | Adaptar consultas y conexión MIT, endpoints lectura y filtros. Probar filtros combinados, vacío, bbox inválido, caracteres especiales, desconexión, unidades y ausencia de escrituras públicas |
| 5. Interfaz | P0, 5-6 h | GeoJSON completo, capas, ficha, leyenda, búsqueda y tabla. Comprobar una cancha real y resultados coincidentes; huecos/MultiPolygon, puntos/líneas, coordenadas, móvil y errores de red |
| 6. Contenedores e integración | P0, 2-3 h | Dos imágenes, proxy /api y configuración externa. Build limpio, arranque, health, API por proxy, TLS a base, ausencia de secretos en bundle/logs |
| 7. Entrega y ensayo | P0, 4-5 h | Plano con leyenda/tabla, exportaciones, README, atribuciones; ensayo cronometrado de edición SIG, consulta y área; comparar contra requisitos y preparar respaldo |

Total base: 26-33 h-persona; reservar 2-3 h adicionales para incidencias. La verificación de campo puede ampliar el plazo: reducir cobertura declarada requiere acuerdo académico, no omitirla silenciosamente.

## Calendario

Día 1, primeras 2 h: resolver límites, asignación y SQL. Horas 2-6: datos/cartografía y estructura API en paralelo entre integrantes. Horas 6-10: primera carga validada y recorrido mapa -> API -> base; dejar una instalación real completa como prueba vertical. Si no existe evidencia universitaria a mitad del día, priorizar levantamiento y reportar bloqueo.

Día 2, horas 0-4: completar filtros, capas, tabla y controles; horas 4-6: contenedores, exportaciones y plano; horas 6-8: pruebas integradas y correcciones; últimas 2 h: congelar cambios, ensayar y preparar respaldo. No iniciar rutas, PWA ni editor web mientras quede algún P0.

## Archivos previstos (no creados en esta auditoría)

- Proyecto/frontend/src/components/MapView.tsx, FilterPanel.tsx y src/api.ts: derivación MIT selectiva de fastapi-with-postgis; reemplazar dominio y geometrías. Legend.tsx, InfrastructureTable.tsx y FeatureDetails.tsx nuevos.
- Proyecto/backend/app/main.py, core/config.py, core/db.py, api/areas.py, schemas/area.py, repositories/area_repo.py: sesiones y consultas adaptadas; modelos comunes nuevos. No copiar migrations/seed del ejemplo.
- Proyecto/database/: SQL común revisado, consultas de control e importación; no ejecutar migraciones remotas durante planificación.
- Proyecto/scripts/validate_data.py e import_data.py: implementación propia; conservar rechazos y manifiesto, nunca modificar raw. No copiar extractor sin licencia.
- Proyecto/GIS/data/processed/: capas verificadas, manifiesto de procedencia, decisiones de inclusión/exclusión y exportaciones por códigos.
- Proyecto/frontend/Dockerfile, backend/Dockerfile, frontend/nginx.conf, compose.yaml, .env.example, .dockerignore: archivos propios; no copiar EmergenciasMvp sin permiso.
- Proyecto/tests/: integración API/datos y aceptación; README, THIRD_PARTY_NOTICES y licencias MIT completas de los fragmentos utilizados. Plano final en Docs/Entrega.

## Dependencias y controles

Runtime mínimo indicado en ARQUITECTURA.md; herramientas SIG solo para ETL, pytest/httpx para API. Fijar versiones y lockfiles al instalar en una fase posterior. No necesita Redis, AWS, Mangum, OSMnx, pyosmium ni pgRouting para la primera entrega.

Pruebas con datos reales autorizados o casos geométricos puramente técnicos separados de la entrega; nunca publicar fixtures como instalaciones. Comparar superficie independiente en SIG y geography documentando diferencias; no fijar un valor esperado inventado. Demostrar que no se aceptan coordenadas fuera de rango, identificadores repetidos, polígonos inválidos ni escritura anónima.

Cierre: todos los P0 verificados, cada instalación publicada tiene evidencia, coordenadas/procedencia preservadas, geometría válida y código estable; plano/tabla coinciden con base. Registrar limitaciones, cobertura y fecha. No afirmar aprobación académica garantizada ni funcionalidades ejecutadas que solo existen en código.

## Bloqueadores y respuesta

SQL común ausente: pedir archivo/versionado y revisar; no reconstruir triggers complejos a ciegas. Límites y propiedad ausentes: solicitar capas y verificar terreno. Validez topológica pendiente: resolver con entorno SIG disponible o instalación autorizada posterior. Licencias ausentes: escribir código propio. Supabase/Docker no probados: reservar verificación en fase 6. Si falta red, respaldo local con datos reales, indicando que no prueba conexión Cloud.

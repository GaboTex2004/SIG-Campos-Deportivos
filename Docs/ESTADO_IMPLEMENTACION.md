# Estado de implementación — 2026-12-02
## Completado en archivos
Estructura Frontend/Backend/GIS/Database/Docs. Interfaz española con mapa protagonista, capas, ficha, filtros, tabla, leyenda y estados. API modular pública de lectura, health/health-db, Swagger, secretos fuera de respuestas. Dockerfiles, Compose principal/dev, Nginx, healthchecks, perfil tools. CLI validación/clasificación/transformación/exportación y preflight de importación bloqueado. Dependencias directas fijadas.
No se declara terminada la fase ejecutable.

## Evidencia ejecutada
- GeoJSON parseado y trasladado sin sobrescritura: SHA-256 antes/después c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6.
- AST Python: 24 archivos válidos.
- Backend Pytest: 5 passed, 1 warning, 1.68 s (plugins externos desactivados y sin cache). Entorno disponible: FastAPI 0.135.3, Pydantic 2.12.5, SQLAlchemy 2.0.48, pytest 9.1.1, HTTPX 0.28.1. **No son las versiones fijadas de la imagen**. Aviso de Starlette/httpx del entorno local, no fallo de prueba.
- Compose config principal: exit 0. Config combinado dev: sin error de modelo observado.
- Clasificación propia ejecutada: 515 pendientes, 1 candidato nominal, 0 confirmados. Atributos y procedencia preservados.
- Topología NO ejecutada: Shapely ausente. validation_report.json documenta bloqueo, no afirma validez.
- npm install intentado: sin completar; modo offline ENOTCACHED. No hay package-lock.json generado. Build falló porque tsc no está instalado; test falló porque vitest no está instalado.
- pip install intentado: WinError 10013 por permisos de socket. No se completó instalación.
- Docker build, up -d --build, ps, logs --tail=100 y run gis validate intentados: acceso denegado al motor docker_engine y lectura config Docker; también aviso buildx no disponible.
- HTTP localhost 5173, 5173/api/health, 8000/api/health, 8000/api/health/db y 8000/docs: no accesibles durante comprobación. No se afirma que haya contenedores saludables.
- compileall no pudo escribir __pycache__; sustituido por análisis AST sin escritura.

## Limitaciones pendientes
Generar lock npm real y construir frontend, ejecutar Vitest y pruebas de navegador (incluidos MultiPolygon/agujeros y responsive); ejecutar GIS con Shapely y sus tests; levantar Docker y verificar HTTP/proxy/healthchecks. Solo entonces se puede declarar primera versión ejecutable validada.
SQL común ausente: repositorios de datos no habilitados. Importador no implementa aún transacciones/upsert porque faltan tablas oficiales; --execute falla de forma explícita. No hay migraciones remotas.
Faltan evidencia universitaria, contornos verificados, fotos y entregables ArcMap. El proyecto SIG completo sigue pendiente.

## Correcciones y siguiente paso
Se corrigió la ubicación canónica y referencias al raw; preservación de huecos con GeoJSON; cierre de sesiones y manejo de configuración ausente; errores sanitizados; separación entre candidato y confirmado. Dependencias GIS no forman parte del backend HTTP.
Próximo paso: ejecutar en entorno con acceso a Docker y registros, generar package-lock con el comando README, luego docker compose up -d --build y las pruebas. No se solicitaron secretos ni se hicieron commits/pushes. Referencias solo se leyeron.

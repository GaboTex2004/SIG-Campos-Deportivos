# Diagnóstico de Supabase y esquema común pendiente

> **Nota de decisión (corrección 2026-12-04):** el proyecto **no dependerá del SQL común del Grupo 2**. Este documento se conserva como diagnóstico histórico de Supabase y como referencia del modelo propuesto; el Grupo 18 diseñará su propio esquema compatible con ArcGIS usando **geometría real por capa**: `MultiPolygon` en `sede`/`area`/`edificio`, `Point` en `punto_interes` y `LineString` en `via`. Ver `Docs/ESPECIFICACIONES.md` y `Database/migrations/001_sig_deportivo_schema.sql`.

Fecha de verificación: 2026-12-02 (consultas de lectura únicamente, sin DDL ni escrituras remotas).

## 1. Estado real verificado en Supabase

- **Conexión TLS (`DATABASE_URL`):** Operativa (`SELECT 1` exitoso, sesión con `default_transaction_read_only=on`).
- **Motor:** PostgreSQL `17.12` (aarch64-unknown-linux-gnu).
- **Extensiones instaladas actualmente:** `pg_stat_statements` (1.11), `pgcrypto` (1.3), `plpgsql` (1.0), `supabase_vault` (0.3.2), `uuid-ossp` (1.1).
- **PostGIS:** **Habilitado** manualmente por el usuario (verificado en vivo vía `GET /api/health/db` → `postgis: true`).
- **Tablas en `public`:** **0 tablas** (`missing_tables`: `sede`, `area`, `edificio`, `punto_interes`, `via`, `tipo_area`, `tipo_punto`, `tipo_via`). `SCHEMA_PENDING` permanece activo.

## 2. Tablas y columnas requeridas por el modelo común (Rectorado 2, v1.0)

Todas las tablas siguientes son **referencia del modelo propuesto**; el Grupo 18 definirá su esquema propio y podrá ajustar nombres, columnas y catálogos. No se depende del script SQL del Grupo 2:

| Tabla | Estado en Supabase | Columnas clave requeridas por API/GIS |
|---|---|---|
| `grupo` | Ausente | `id` (smallint PK 1..22), `codigo`, `tema`, `contacto` |
| `sede` | Ausente | `id`, `codigo`, `nombre`, `tipo`, `municipio`, `direccion`, `geom` (MultiPolygon 4326), `area_m2`, `grupo_id` |
| `unidad` | Ausente | `id`, `codigo`, `nombre`, `sigla`, `alias`, `tipo`, `padre_id`, `grupo_id` |
| `tipo_area` | Ausente | `id`, `codigo`, `nombre`, `categoria`, `color`, `icono`, `orden`, `descripcion` |
| `tipo_punto` | Ausente | `id`, `codigo`, `nombre`, `categoria`, `color`, `icono`, `orden`, `descripcion` |
| `tipo_via` | Ausente | `id`, `codigo`, `nombre`, `categoria`, `color`, `icono`, `orden`, `descripcion` |
| `tipo_ambiente` | Ausente | `id`, `codigo`, `nombre`, `categoria`, `color`, `icono`, `orden`, `descripcion` |
| `area` | Ausente | `id`, `codigo`, `tipo_area_id`, `nombre`, `sede_id`, `unidad_id`, `material`, `capacidad`, `acceso`, `nota`, `geom` (MultiPolygon 4326), `area_m2`, `verificado_en`, `grupo_id` |
| `edificio` | Ausente | `id`, `codigo`, `nombre`, `alias`, `sede_id`, `uso`, `pisos`, `ascensor`, `descripcion`, `geom` (MultiPolygon 4326), `centro` (Point), `area_m2`, `grupo_id` |
| `punto_interes` | Ausente | `id`, `codigo`, `tipo_punto_id`, `nombre`, `edificio_id`, `sede_id`, `piso`, `accesible`, `nota`, `extintor_agente`, `extintor_kg`, `extintor_vence`, `verificado_en`, `geom` (Point 4326), `grupo_id` |
| `via` | Ausente | `id`, `codigo`, `tipo_via_id`, `nombre`, `sede_id`, `origen`, `destino`, `superficie`, `techado`, `accesible`, `longitud_m`, `verificado_en`, `geom` (LineString 4326), `grupo_id` |
| `via_nodo` | Ausente | `id`, `geom` (Point 4326) — red derivada para Grupo 22 |
| `foto` | Ausente | `id`, `edificio_id`, `ambiente_id`, `punto_interes_id`, `area_id`, `ruta`, `tipo`, `principal`, `grupo_id` |

## 3. Pasos bloqueados hasta recibir autorización y SQL oficial

1. Diseñar y versionar en `Database/migrations/` el esquema propio del Grupo 18 (no se espera el SQL del Grupo 2).
2. Con autorización expresa del usuario, habilitar PostGIS en Supabase (`CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA extensions;`) y ejecutar el SQL oficial.
3. Configurar un rol PostgreSQL de solo lectura para el Backend y un rol separado con permisos de escritura controlada para `GIS/scripts/import_data.py`.
4. Verificar nombres exactos de columnas/vistas (`v_leyenda`, etc.) contra las consultas implementadas en el Backend.

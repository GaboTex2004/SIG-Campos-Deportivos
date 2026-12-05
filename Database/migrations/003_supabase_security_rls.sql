-- =====================================================================
-- SIG Deportivo UAGRM — Grupo 18
-- Seguridad Supabase: RLS, permisos de Data API, vistas SECURITY INVOKER
-- y separación de roles (solo lectura para Backend vs escritura controlada
-- para el importador GIS).
--
-- Ejecutar DESPUÉS de 001_sig_deportivo_schema.sql y 002_seed_catalogos.sql,
-- ÚNICAMENTE con autorización expresa del responsable del proyecto.
-- Idempotente: puede re-ejecutarse sin errores.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- 1. Endurecer search_path de función trigger (Supabase Security Advisor)
-- ---------------------------------------------------------------------
ALTER FUNCTION public.set_actualizado_en() SET search_path = public, pg_catalog;

-- ---------------------------------------------------------------------
-- 2. Vistas con SECURITY INVOKER (evita bypass de RLS como propietario)
-- ---------------------------------------------------------------------
ALTER VIEW public.v_leyenda SET (security_invoker = true);
ALTER VIEW public.v_mapa SET (security_invoker = true);
ALTER VIEW public.v_control_calidad SET (security_invoker = true);

-- ---------------------------------------------------------------------
-- 3. Habilitar Row Level Security (RLS) en TODAS las tablas del esquema
-- ---------------------------------------------------------------------
ALTER TABLE public.schema_version ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sede ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.unidad ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tipo_area ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tipo_punto ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tipo_via ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.deporte ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.area ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.edificio ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.punto_interes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.via ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.area_deporte ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.foto ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.carga ENABLE ROW LEVEL SECURITY;

-- ---------------------------------------------------------------------
-- 4. Bloquear escrituras públicas (PUBLIC / anon / authenticated)
--    La aplicación web pública y la Data API son estrictamente solo lectura.
-- ---------------------------------------------------------------------
DO $$
DECLARE
    r text;
    t text;
    all_tables text[] := ARRAY[
        'schema_version', 'sede', 'unidad', 'tipo_area', 'tipo_punto',
        'tipo_via', 'deporte', 'area', 'edificio', 'punto_interes',
        'via', 'area_deporte', 'foto', 'carga'
    ];
    public_read_tables text[] := ARRAY[
        'sede', 'unidad', 'tipo_area', 'tipo_punto', 'tipo_via', 'deporte',
        'area', 'edificio', 'punto_interes', 'via', 'area_deporte', 'foto'
    ];
BEGIN
    FOREACH t IN ARRAY all_tables LOOP
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC', t);
    END LOOP;
    REVOKE ALL ON public.v_leyenda, public.v_mapa, public.v_control_calidad FROM PUBLIC;

    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            FOREACH t IN ARRAY all_tables LOOP
                EXECUTE format('REVOKE ALL ON TABLE public.%I FROM %I', t, r);
            END LOOP;
            EXECUTE format('REVOKE ALL ON public.v_control_calidad FROM %I', r);
            -- Permitir solo lectura a catálogos y registros verificados (filtrados por RLS)
            FOREACH t IN ARRAY public_read_tables LOOP
                EXECUTE format('GRANT SELECT ON TABLE public.%I TO %I', t, r);
            END LOOP;
            EXECUTE format('GRANT SELECT ON public.v_leyenda, public.v_mapa TO %I', r);
        END IF;
    END LOOP;
END;
$$;

-- ---------------------------------------------------------------------
-- 5. Políticas RLS de solo lectura (sin políticas de INSERT/UPDATE/DELETE
--    para roles públicos; solo filas verificadas con evidencia son visibles)
-- ---------------------------------------------------------------------
DO $$
DECLARE
    t text;
BEGIN
    -- Catálogos y territorio: lectura pública permitida
    FOREACH t IN ARRAY ARRAY['sede', 'unidad', 'tipo_area', 'tipo_punto', 'tipo_via', 'deporte'] LOOP
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', 'public_read_' || t, t);
        EXECUTE format(
            'CREATE POLICY %I ON public.%I FOR SELECT USING (true)',
            'public_read_' || t, t
        );
    END LOOP;

    -- Capas geográficas: SOLO registros verificados con evidencia y fecha
    FOREACH t IN ARRAY ARRAY['area', 'edificio', 'punto_interes', 'via'] LOOP
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', 'public_read_verified_' || t, t);
        EXECUTE format(
            'CREATE POLICY %I ON public.%I FOR SELECT '
            'USING (verificado = true AND evidencia IS NOT NULL AND verificado_en IS NOT NULL)',
            'public_read_verified_' || t, t
        );
    END LOOP;
END;
$$;

DROP POLICY IF EXISTS public_read_verified_area_deporte ON public.area_deporte;
CREATE POLICY public_read_verified_area_deporte ON public.area_deporte
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.area a
            WHERE a.id = area_deporte.area_id
              AND a.verificado = true
              AND a.evidencia IS NOT NULL
              AND a.verificado_en IS NOT NULL
        )
    );

DROP POLICY IF EXISTS public_read_verified_foto ON public.foto;
CREATE POLICY public_read_verified_foto ON public.foto
    FOR SELECT
    USING (
        (area_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM public.area a WHERE a.id = foto.area_id AND a.verificado = true
        ))
        OR (edificio_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM public.edificio e WHERE e.id = foto.edificio_id AND e.verificado = true
        ))
        OR (punto_interes_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM public.punto_interes p WHERE p.id = foto.punto_interes_id AND p.verificado = true
        ))
        OR (via_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM public.via v WHERE v.id = foto.via_id AND v.verificado = true
        ))
    );

-- Nota: schema_version y carga tienen RLS habilitado SIN políticas públicas
-- ni GRANT SELECT para anon/authenticated -> acceso denegado vía Data API.

-- ---------------------------------------------------------------------
-- 6. Plantilla de roles dedicados (opcional; requiere privilegio CREATEROLE
--    o ejecución por administrador en PostgreSQL/Supabase):
--
--    -- Rol de SOLO LECTURA para Backend FastAPI (DATABASE_URL del servidor web):
--    CREATE ROLE sig_g18_readonly LOGIN PASSWORD '<GENERAR_SECRETO_SEGURO>';
--    ALTER ROLE sig_g18_readonly SET default_transaction_read_only = on;
--    GRANT USAGE ON SCHEMA public TO sig_g18_readonly;
--    GRANT SELECT ON ALL TABLES IN SCHEMA public TO sig_g18_readonly;
--
--    -- Rol de ESCRITURA CONTROLADA exclusivo para GIS/scripts/import_data.py --execute:
--    CREATE ROLE sig_g18_importer LOGIN PASSWORD '<GENERAR_SECRETO_SEGURO>' BYPASSRLS;
--    GRANT USAGE ON SCHEMA public TO sig_g18_importer;
--    GRANT SELECT ON public.schema_version, public.sede, public.unidad,
--                    public.tipo_area, public.tipo_punto, public.tipo_via,
--                    public.deporte TO sig_g18_importer;
--    GRANT SELECT, INSERT, UPDATE, DELETE ON public.area, public.edificio,
--                    public.punto_interes, public.via, public.area_deporte,
--                    public.foto, public.carga TO sig_g18_importer;
--    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO sig_g18_importer;
-- ---------------------------------------------------------------------

INSERT INTO public.schema_version (version, descripcion)
VALUES (3, 'Seguridad Supabase: RLS en todas las tablas, vistas security_invoker y bloqueo de escrituras públicas')
ON CONFLICT (version) DO NOTHING;

COMMIT;

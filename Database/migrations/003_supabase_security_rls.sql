-- =====================================================================
-- SIG Deportivo UAGRM — Grupo 18
-- Seguridad Supabase / PostgreSQL: RLS, vistas SECURITY INVOKER,
-- privilegios predeterminados y roles de mínimo privilegio SIN BYPASSRLS.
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
-- 2. Vistas con SECURITY INVOKER (respeta siempre RLS del invocador)
-- ---------------------------------------------------------------------
ALTER VIEW public.v_leyenda SET (security_invoker = true);
ALTER VIEW public.v_mapa SET (security_invoker = true);
ALTER VIEW public.v_control_calidad SET (security_invoker = true);

-- ---------------------------------------------------------------------
-- 3. Habilitar Row Level Security (RLS) en TODAS las 14 tablas del esquema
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
-- 4. Provisionar roles dedicados (NOLOGIN por defecto, SIN BYPASSRLS,
--    sin contraseñas embebidas en SQL). Si el ejecutor tiene CREATEROLE
--    o es superusuario los crea automáticamente; luego el administrador
--    habilita LOGIN con contraseña segura según PROCEDIMIENTO_INSTALACION_SUPABASE.md.
-- ---------------------------------------------------------------------
DO $$
DECLARE
    can_create_role boolean;
BEGIN
    SELECT (rolsuper OR rolcreaterole)
    INTO can_create_role
    FROM pg_roles
    WHERE rolname = current_user;

    IF can_create_role THEN
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sig_g18_readonly') THEN
            CREATE ROLE sig_g18_readonly NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
        END IF;
        ALTER ROLE sig_g18_readonly NOBYPASSRLS;
        ALTER ROLE sig_g18_readonly SET default_transaction_read_only = on;

        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sig_g18_importer') THEN
            CREATE ROLE sig_g18_importer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
        END IF;
        -- Jamás otorgar BYPASSRLS global al importador: opera mediante políticas RLS grupo_id = 18
        ALTER ROLE sig_g18_importer NOBYPASSRLS;
    END IF;
END;
$$;

-- ---------------------------------------------------------------------
-- 5. Privilegios de mínimo alcance + default privileges endurecidos
-- ---------------------------------------------------------------------
DO $$
DECLARE
    r text;
    t text;
    s text;
    all_tables text[] := ARRAY[
        'schema_version', 'sede', 'unidad', 'tipo_area', 'tipo_punto',
        'tipo_via', 'deporte', 'area', 'edificio', 'punto_interes',
        'via', 'area_deporte', 'foto', 'carga'
    ];
    public_read_tables text[] := ARRAY[
        'sede', 'unidad', 'tipo_area', 'tipo_punto', 'tipo_via', 'deporte',
        'area', 'edificio', 'punto_interes', 'via', 'area_deporte', 'foto'
    ];
    importer_catalog_tables text[] := ARRAY[
        'schema_version', 'sede', 'unidad', 'tipo_area', 'tipo_punto', 'tipo_via', 'deporte'
    ];
    importer_write_tables text[] := ARRAY[
        'area', 'edificio', 'punto_interes', 'via', 'area_deporte', 'foto'
    ];
    importer_sequences text[] := ARRAY[
        'area_id_seq', 'edificio_id_seq', 'punto_interes_id_seq',
        'via_id_seq', 'foto_id_seq', 'carga_id_seq'
    ];
BEGIN
    -- Revocar privilegios globales a PUBLIC
    FOREACH t IN ARRAY all_tables LOOP
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC', t);
    END LOOP;
    REVOKE ALL ON public.v_leyenda, public.v_mapa, public.v_control_calidad FROM PUBLIC;
    REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;

    -- Asegurar que futuras tablas/secuencias no hereden permisos a PUBLIC ni roles web
    ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM PUBLIC;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM PUBLIC;

    -- Roles de SOLO LECTURA (Supabase Data API anon/authenticated + Backend sig_g18_readonly)
    -- Nunca pueden consultar `carga`, `schema_version` ni `v_control_calidad`, ni escribir, ni usar secuencias.
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated', 'sig_g18_readonly'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('GRANT USAGE ON SCHEMA public TO %I', r);
            FOREACH t IN ARRAY all_tables LOOP
                EXECUTE format('REVOKE ALL ON TABLE public.%I FROM %I', t, r);
            END LOOP;
            EXECUTE format('REVOKE ALL ON public.v_leyenda, public.v_mapa, public.v_control_calidad FROM %I', r);
            EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM %I', r);
            EXECUTE format('ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM %I', r);
            EXECUTE format('ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM %I', r);

            FOREACH t IN ARRAY public_read_tables LOOP
                EXECUTE format('GRANT SELECT ON TABLE public.%I TO %I', t, r);
            END LOOP;
            EXECUTE format('GRANT SELECT ON public.v_leyenda, public.v_mapa TO %I', r);
        END IF;
    END LOOP;

    -- Rol de ESCRITURA CONTROLADA (GIS/scripts/import_data.py --execute) SIN BYPASSRLS:
    --   * Solo lectura sobre catálogos y schema_version
    --   * SELECT/INSERT/UPDATE/DELETE únicamente en capas geográficas (acotado por RLS a grupo_id = 18)
    --   * Solo SELECT/INSERT en `carga` (auditoría append-only; no puede borrar ni alterar cargas previas)
    --   * USAGE/SELECT exclusivamente sobre secuencias de las tablas que escribe
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sig_g18_importer') THEN
        GRANT USAGE ON SCHEMA public TO sig_g18_importer;
        FOREACH t IN ARRAY all_tables LOOP
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM sig_g18_importer', t);
        END LOOP;
        REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM sig_g18_importer;
        REVOKE ALL ON public.v_leyenda, public.v_mapa, public.v_control_calidad FROM sig_g18_importer;

        FOREACH t IN ARRAY importer_catalog_tables LOOP
            EXECUTE format('GRANT SELECT ON TABLE public.%I TO sig_g18_importer', t);
        END LOOP;
        FOREACH t IN ARRAY importer_write_tables LOOP
            EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.%I TO sig_g18_importer', t);
        END LOOP;
        GRANT SELECT, INSERT ON TABLE public.carga TO sig_g18_importer;
        GRANT SELECT ON public.v_leyenda, public.v_mapa, public.v_control_calidad TO sig_g18_importer;

        FOREACH s IN ARRAY importer_sequences LOOP
            IF to_regclass(format('public.%I', s)) IS NOT NULL THEN
                EXECUTE format('GRANT USAGE, SELECT ON SEQUENCE public.%I TO sig_g18_importer', s);
            END IF;
        END LOOP;
    END IF;
END;
$$;

-- ---------------------------------------------------------------------
-- 6. Políticas RLS de solo lectura (roles públicos y sig_g18_readonly)
--    * Sin políticas de INSERT/UPDATE/DELETE para roles públicos.
--    * Instalaciones pendientes (`verificado = false`) son INVISIBLES.
-- ---------------------------------------------------------------------
DO $$
DECLARE
    t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['sede', 'unidad', 'tipo_area', 'tipo_punto', 'tipo_via', 'deporte'] LOOP
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', 'public_read_' || t, t);
        EXECUTE format(
            'CREATE POLICY %I ON public.%I FOR SELECT USING (true)',
            'public_read_' || t, t
        );
    END LOOP;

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
            SELECT 1 FROM public.area a
            WHERE a.id = foto.area_id AND a.verificado = true AND a.evidencia IS NOT NULL AND a.verificado_en IS NOT NULL
        ))
        OR (edificio_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM public.edificio e
            WHERE e.id = foto.edificio_id AND e.verificado = true AND e.evidencia IS NOT NULL AND e.verificado_en IS NOT NULL
        ))
        OR (punto_interes_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM public.punto_interes p
            WHERE p.id = foto.punto_interes_id AND p.verificado = true AND p.evidencia IS NOT NULL AND p.verificado_en IS NOT NULL
        ))
        OR (via_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM public.via v
            WHERE v.id = foto.via_id AND v.verificado = true AND v.evidencia IS NOT NULL AND v.verificado_en IS NOT NULL
        ))
    );

-- ---------------------------------------------------------------------
-- 7. Políticas RLS específicas para `sig_g18_importer` (SIN BYPASSRLS)
--    Restringidas estrictamente a autoría `grupo_id = 18` (no puede
--    alterar ni eliminar filas de otros grupos universitarios).
-- ---------------------------------------------------------------------
DO $$
DECLARE
    t text;
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sig_g18_importer') THEN
        FOREACH t IN ARRAY ARRAY['area', 'edificio', 'punto_interes', 'via'] LOOP
            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', 'importer_g18_manage_' || t, t);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR ALL TO sig_g18_importer '
                'USING (grupo_id = 18) WITH CHECK (grupo_id = 18)',
                'importer_g18_manage_' || t, t
            );
        END LOOP;

        DROP POLICY IF EXISTS importer_g18_manage_area_deporte ON public.area_deporte;
        CREATE POLICY importer_g18_manage_area_deporte ON public.area_deporte
            FOR ALL TO sig_g18_importer
            USING (
                EXISTS (
                    SELECT 1 FROM public.area a
                    WHERE a.id = area_deporte.area_id AND a.grupo_id = 18
                )
            )
            WITH CHECK (
                EXISTS (
                    SELECT 1 FROM public.area a
                    WHERE a.id = area_deporte.area_id AND a.grupo_id = 18
                )
            );

        DROP POLICY IF EXISTS importer_g18_manage_foto ON public.foto;
        CREATE POLICY importer_g18_manage_foto ON public.foto
            FOR ALL TO sig_g18_importer
            USING (
                (area_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.area a WHERE a.id = foto.area_id AND a.grupo_id = 18))
                OR (edificio_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.edificio e WHERE e.id = foto.edificio_id AND e.grupo_id = 18))
                OR (punto_interes_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.punto_interes p WHERE p.id = foto.punto_interes_id AND p.grupo_id = 18))
                OR (via_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.via v WHERE v.id = foto.via_id AND v.grupo_id = 18))
            )
            WITH CHECK (
                (area_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.area a WHERE a.id = foto.area_id AND a.grupo_id = 18))
                OR (edificio_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.edificio e WHERE e.id = foto.edificio_id AND e.grupo_id = 18))
                OR (punto_interes_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.punto_interes p WHERE p.id = foto.punto_interes_id AND p.grupo_id = 18))
                OR (via_id IS NOT NULL AND EXISTS (SELECT 1 FROM public.via v WHERE v.id = foto.via_id AND v.grupo_id = 18))
            );

        DROP POLICY IF EXISTS importer_g18_read_schema_version ON public.schema_version;
        CREATE POLICY importer_g18_read_schema_version ON public.schema_version
            FOR SELECT TO sig_g18_importer USING (true);

        DROP POLICY IF EXISTS importer_g18_read_carga ON public.carga;
        CREATE POLICY importer_g18_read_carga ON public.carga
            FOR SELECT TO sig_g18_importer USING (true);

        DROP POLICY IF EXISTS importer_g18_insert_carga ON public.carga;
        CREATE POLICY importer_g18_insert_carga ON public.carga
            FOR INSERT TO sig_g18_importer WITH CHECK (true);
    END IF;
END;
$$;

-- Nota: `schema_version` y `carga` tienen RLS habilitado SIN políticas ni GRANT
-- para PUBLIC, anon, authenticated ni sig_g18_readonly -> bloqueados vía Data API y Backend web.

INSERT INTO public.schema_version (version, descripcion)
VALUES (3, 'Seguridad Supabase: RLS en 14 tablas, vistas security_invoker, roles de mínimo privilegio sin BYPASSRLS y políticas grupo_id=18')
ON CONFLICT (version) DO UPDATE
SET descripcion = EXCLUDED.descripcion;

COMMIT;

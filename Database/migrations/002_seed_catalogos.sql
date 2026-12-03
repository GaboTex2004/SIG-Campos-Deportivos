-- =====================================================================
-- SIG Deportivo UAGRM — Grupo 18
-- Catálogos iniciales del esquema propio (v2).
--
-- Este script solo inserta/actualiza catálogos y sedes. No carga geometrías
-- ni registros deportivos: los datos reales requieren verificación y
-- digitalización previas.
--
-- Ejecutar después de 001_sig_deportivo_schema.sql y solo con autorización.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- Tipos de área deportiva (polígonos)
-- ---------------------------------------------------------------------
INSERT INTO tipo_area (codigo, nombre, categoria, color, icono, orden, descripcion) VALUES
    ('CANCHA_FUTBOL',    'Cancha de fútbol',    'deportivo', '#1A7F37', 'soccer',     10, 'Cancha de fútbol, natural o sintética.'),
    ('CANCHA_MULTIPLE',  'Cancha múltiple',     'deportivo', '#1A7F37', 'basketball', 20, 'Cancha multideportiva o polifuncional.'),
    ('PISTA_ATLETISMO',  'Pista de atletismo',  'deportivo', '#B45309', 'running',    30, 'Pista de atletismo o circuito de running.'),
    ('PISCINA',          'Piscina',             'deportivo', '#0E7490', 'pool',       40, 'Piscina deportiva o de entrenamiento.'),
    ('ESTADIO',          'Estadio',             'deportivo', '#1A7F37', 'stadium',    50, 'Estadio o complejo deportivo principal.'),
    ('CENTRO_DEPORTIVO', 'Centro deportivo',    'deportivo', '#1A7F37', 'building',   60, 'Centro deportivo o complejo de canchas.'),
    ('PISTA',            'Pista deportiva',     'deportivo', '#B45309', 'track',      70, 'Pista o circuito deportivo no clasificado.'),
    ('ESTACION_FITNESS', 'Estación de ejercicio','deportivo', '#1A7F37', 'fitness',    80, 'Estación de ejercicio al aire libre.'),
    ('OTRO_AREA',        'Otra área deportiva', 'deportivo', '#6B7280', 'map',        90, 'Área deportiva pendiente de clasificación específica.')
ON CONFLICT (codigo) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    categoria = EXCLUDED.categoria,
    color = EXCLUDED.color,
    icono = EXCLUDED.icono,
    orden = EXCLUDED.orden,
    descripcion = EXCLUDED.descripcion;

-- ---------------------------------------------------------------------
-- Tipos de punto de interés (huella poligonal real)
-- ---------------------------------------------------------------------
INSERT INTO tipo_punto (codigo, nombre, categoria, color, icono, orden, descripcion) VALUES
    ('ENTRADA',   'Entrada',              'acceso',            '#24292F', 'door',     10, 'Acceso peatonal o vehicular.'),
    ('SANITARIO', 'Sanitario',            'servicios_basicos', '#0969DA', 'restroom', 20, 'Servicio sanitario o vestuario.'),
    ('SERVICIO',  'Servicio',             'servicios_basicos', '#0969DA', 'info',     30, 'Punto de servicio o información.'),
    ('SEGURIDAD', 'Seguridad',            'seguridad',         '#B91C1C', 'shield',   40, 'Punto de control o seguridad.'),
    ('OTRO_PUNTO','Otro punto de interés','otro',              '#6B7280', 'map-pin',  90, 'Punto de interés pendiente de clasificación.')
ON CONFLICT (codigo) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    categoria = EXCLUDED.categoria,
    color = EXCLUDED.color,
    icono = EXCLUDED.icono,
    orden = EXCLUDED.orden,
    descripcion = EXCLUDED.descripcion;

-- ---------------------------------------------------------------------
-- Tipos de vía (huella poligonal real)
-- ---------------------------------------------------------------------
INSERT INTO tipo_via (codigo, nombre, categoria, color, icono, orden, descripcion) VALUES
    ('SENDERO',         'Sendero peatonal',    'peatonal',  '#A0522D', 'walk',   10, 'Sendero o paso peatonal.'),
    ('ACERA',           'Acera',               'peatonal',  '#A0522D', 'walk',   20, 'Acera o circulación peatonal.'),
    ('PASILLO_TECHADO', 'Pasillo techado',     'peatonal',  '#A0522D', 'route',  30, 'Pasillo cubierto dentro del recinto.'),
    ('CALLE',           'Calle interna',       'vehicular', '#6B7280', 'road',   40, 'Vía vehicular interna.'),
    ('OTRO_VIA',        'Otra vía',            'mixta',     '#8B5CF6', 'route',  90, 'Vía pendiente de clasificación.')
ON CONFLICT (codigo) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    categoria = EXCLUDED.categoria,
    color = EXCLUDED.color,
    icono = EXCLUDED.icono,
    orden = EXCLUDED.orden,
    descripcion = EXCLUDED.descripcion;

-- ---------------------------------------------------------------------
-- Deportes
-- ---------------------------------------------------------------------
INSERT INTO deporte (codigo, nombre, color, icono, orden) VALUES
    ('FUTBOL',         'Fútbol',          '#1A7F37', 'soccer',     10),
    ('FUTBOL_SALA',    'Fútbol de salón', '#1A7F37', 'soccer',     20),
    ('BASQUET',        'Básquet',         '#B45309', 'basketball', 30),
    ('VOLEIBOL',       'Voleibol',        '#0E7490', 'volleyball', 40),
    ('TENIS',          'Tenis',           '#7C3AED', 'tennis',     50),
    ('PADEL',          'Pádel',           '#7C3AED', 'padel',      60),
    ('RAQUETBOL',      'Raquetbol',       '#7C3AED', 'racquet',    70),
    ('NATACION',       'Natación',        '#0E7490', 'pool',       80),
    ('ATLETISMO',      'Atletismo',       '#B45309', 'running',    90),
    ('MULTIDEPORTIVO', 'Multideportivo',  '#1A7F37', 'multi',     100),
    ('FITNESS',        'Ejercicio',       '#1A7F37', 'fitness',   110),
    ('OTRO',           'Otro deporte',    '#6B7280', 'map',       120)
ON CONFLICT (codigo) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    color = EXCLUDED.color,
    icono = EXCLUDED.icono,
    orden = EXCLUDED.orden;

-- ---------------------------------------------------------------------
-- Sedes iniciales (sin geometría hasta verificación/digitalización)
-- ---------------------------------------------------------------------
INSERT INTO sede (codigo, nombre, tipo, municipio) VALUES
    ('CAMPUS',    'Campus Universitario', 'campus',                'Santa Cruz de la Sierra'),
    ('CU',        'Ciudad Universitaria', 'ciudad_universitaria',  'Santa Cruz de la Sierra'),
    ('VALLECITO', 'El Vallecito',         'vallecito',             'Santa Cruz de la Sierra')
ON CONFLICT (codigo) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    tipo = EXCLUDED.tipo,
    municipio = EXCLUDED.municipio;

INSERT INTO schema_version (version, descripcion)
VALUES (2, 'Catálogos iniciales: tipos de área/punto/vía, deportes y sedes')
ON CONFLICT (version) DO NOTHING;

COMMIT;

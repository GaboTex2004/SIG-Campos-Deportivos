import { describe, expect, test } from 'vitest';
import {
  computeFacetOptions,
  extractFeatureOrigin,
  extractFeatureSports,
  featureKey,
  filterBoundariesBySede,
  filterFeatures,
  filterSports,
  groupByLayer,
} from '../src/shared/utils/filter';
import {
  BASEMAP_OPTIONS,
  DEFAULT_BASEMAP,
  DEFAULT_COLORS,
  DEFAULT_LEGEND,
  DEFAULT_TILE_URL,
  ESRI_DARK_REFERENCE_URL,
  ESRI_DARK_TILE_URL,
  MAP_ATTRIBUTION,
  STATUS_MESSAGES,
  buildHaloSignature,
  collectRenderedKeys,
  computeViewportForState,
  resolveTileConfig,
  styleForFeature,
} from '../src/features/map/mapConfig';
import { ApiError } from '../src/shared/api/client';
import type { SportsFeature } from '../src/features/sports/sports.types';

function makeCandidate(
  osm_id: string,
  sede: 'CU' | 'CAMPUS' | 'VALLECITO',
  sede_nombre: string,
  leisure: string,
  sport: string | null,
  area_m2_preliminar: number | null,
  nombre_registrado: string | null = null,
  geomType: 'Polygon' | 'Point' = 'Polygon'
): SportsFeature {
  const sports = sport ? sport.split(';') : [];
  const catMap: Record<string, [string, string]> = {
    pitch: ['CANCHA', 'Cancha deportiva'],
    swimming_pool: ['PISCINA', 'Piscina'],
    stadium: ['ESTADIO', 'Estadio'],
    sports_centre: ['CENTRO_DEPORTIVO', 'Centro deportivo'],
  };
  const [categoria, categoria_nombre] = catMap[leisure] || ['DEPORTIVO', 'Deportivo'];
  return {
    type: 'Feature',
    id: osm_id,
    geometry:
      geomType === 'Point'
        ? { type: 'Point', coordinates: [-63.1983508, -17.773989] }
        : {
            type: 'Polygon',
            coordinates: [
              [
                [-63.195, -17.775],
                [-63.194, -17.775],
                [-63.194, -17.774],
                [-63.195, -17.774],
                [-63.195, -17.775],
              ],
            ],
          },
    properties: {
      layer: 'candidato_pendiente',
      estado_verificacion: 'pendiente',
      es_nombre_oficial: false,
      codigo: osm_id,
      osm_id,
      geom_type: geomType,
      nombre: nombre_registrado || `${categoria_nombre} — candidato OSM`,
      nombre_registrado,
      sede,
      sede_nombre,
      categoria,
      categoria_nombre,
      tipo: categoria,
      tipo_nombre: categoria_nombre,
      leisure,
      sport,
      sports,
      area_m2_preliminar,
    },
  };
}

// Regression dataset reproducing the exact 21 original spatial candidates (Campus + CU)
const ORIGINAL_21_CANDIDATES: SportsFeature[] = [
  makeCandidate('way/250692718', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'soccer', 7122.07),
  makeCandidate('way/250729700', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'soccer;basketball', 1004.02),
  makeCandidate('way/310141580', 'CAMPUS', 'Campus Universitario Universidad Autónoma Gabriel René Moreno', 'sports_centre', 'soccer;basketball;volleyball', 1554.19, 'Cancha Municipal'),
  makeCandidate('way/310183794', 'CAMPUS', 'Campus Universitario Universidad Autónoma Gabriel René Moreno', 'pitch', 'soccer', 5939.85),
  makeCandidate('way/315893186', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'soccer', 1892.64),
  makeCandidate('way/403957510', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'soccer', 519.73),
  makeCandidate('way/403957511', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'soccer', 478.17),
  makeCandidate('way/403957514', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'soccer', 675.32),
  makeCandidate('way/410580331', 'CAMPUS', 'Campus Universitario Universidad Autónoma Gabriel René Moreno', 'pitch', 'soccer', 353.39),
  makeCandidate('way/576077688', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'soccer', 1323.06),
  makeCandidate('way/1210825959', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'basketball', 596.43),
  makeCandidate('way/1210825968', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'basketball', 1175.94),
  makeCandidate('way/1210825969', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'basketball', 1175.94),
  makeCandidate('way/1210826005', 'CU', 'Ciudadela Universitaria UAGRM', 'pitch', 'basketball', 475.66),
  makeCandidate('way/1361963593', 'CU', 'Ciudadela Universitaria UAGRM', 'swimming_pool', null, 14.86),
  makeCandidate('way/1362027509', 'CU', 'Ciudadela Universitaria UAGRM', 'swimming_pool', null, 30.35),
  makeCandidate('way/1362027510', 'CU', 'Ciudadela Universitaria UAGRM', 'swimming_pool', null, 56.34),
  makeCandidate('way/1362027511', 'CU', 'Ciudadela Universitaria UAGRM', 'swimming_pool', null, 10.51),
  makeCandidate('way/1362027512', 'CU', 'Ciudadela Universitaria UAGRM', 'swimming_pool', null, 31.33),
  makeCandidate('way/1363832285', 'CU', 'Ciudadela Universitaria UAGRM', 'swimming_pool', null, 35.3),
  makeCandidate('node/4062511758', 'CU', 'Ciudadela Universitaria UAGRM', 'stadium', 'multi', null, 'Estadio Universitario', 'Point'),
];

// Additional 5 candidates discovered in El Vallecito Overpass extraction
const VALLECITO_5_CANDIDATES: SportsFeature[] = [
  makeCandidate('way/490056682', 'VALLECITO', 'UAGRM El Vallecito', 'pitch', 'soccer', 6816.61),
  makeCandidate('way/1098340800', 'VALLECITO', 'UAGRM El Vallecito', 'sports_centre', 'multi', 1661.66),
  makeCandidate('way/1371898120', 'VALLECITO', 'UAGRM El Vallecito', 'pitch', 'soccer', 7265.57),
  makeCandidate('way/1371898121', 'VALLECITO', 'UAGRM El Vallecito', 'pitch', 'multi', 557.3),
  makeCandidate('way/1371898122', 'VALLECITO', 'UAGRM El Vallecito', 'pitch', 'multi', 539.08),
];

const ALL_26_CANDIDATES = [...ORIGINAL_21_CANDIDATES, ...VALLECITO_5_CANDIDATES];

describe('Regression suite on 21 original real candidates + El Vallecito extension', () => {
  test('matches exact expected counts on the 21 original candidates', () => {
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Fútbol' })).toHaveLength(10);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'futbol' })).toHaveLength(10);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'soccer' })).toHaveLength(10);

    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Básquet' })).toHaveLength(6);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'basquetbol' })).toHaveLength(6);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'baloncesto' })).toHaveLength(6);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'basketball' })).toHaveLength(6);

    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Piscina' })).toHaveLength(6);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'natación' })).toHaveLength(6);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Estadio' })).toHaveLength(1);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Municipal' })).toHaveLength(1);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: '1210825968' })).toHaveLength(1);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'way/1210825968' })).toHaveLength(1);

    // Sedes: CU vs CAMPUS must NEVER cross-contaminate
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'CU' })).toHaveLength(18);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Ciudad Universitaria' })).toHaveLength(18);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Ciudadela Universitaria' })).toHaveLength(18);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'CAMPUS' })).toHaveLength(3);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'Campus Universitario' })).toHaveLength(3);
    expect(filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'VALLECITO' })).toHaveLength(0);
  });

  test('matches updated counts after incorporating the 5 El Vallecito candidates', () => {
    expect(ALL_26_CANDIDATES).toHaveLength(26);
    expect(filterFeatures(ALL_26_CANDIDATES, { q: 'fútbol' })).toHaveLength(12);
    expect(filterFeatures(ALL_26_CANDIDATES, { q: 'básquet' })).toHaveLength(6);
    expect(filterFeatures(ALL_26_CANDIDATES, { q: 'El Vallecito' })).toHaveLength(5);
    expect(filterFeatures(ALL_26_CANDIDATES, { q: 'vallecito' })).toHaveLength(5);
    expect(filterFeatures(ALL_26_CANDIDATES, { q: 'multideportivo' })).toHaveLength(4);
  });

  test('handles multi-word queries in any order, extra spaces, multi-sport, and does NOT infer sports from multi', () => {
    const q1 = filterFeatures(ORIGINAL_21_CANDIDATES, { q: '  básquet   CU  ' });
    const q2 = filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'cu baloncesto' });
    expect(q1.map((f) => f.properties.osm_id)).toEqual(q2.map((f) => f.properties.osm_id));
    expect(q1).toHaveLength(5);

    // way/250729700 (soccer;basketball) must appear in BOTH fútbol and básquet
    const soccerIds = filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'fútbol' }).map((f) => f.properties.osm_id);
    const basketIds = filterFeatures(ORIGINAL_21_CANDIDATES, { q: 'básquet' }).map((f) => f.properties.osm_id);
    expect(soccerIds).toContain('way/250729700');
    expect(basketIds).toContain('way/250729700');

    // node/4062511758 (sport=multi) must NOT be falsely assigned to fútbol or básquet
    expect(soccerIds).not.toContain('node/4062511758');
    expect(basketIds).not.toContain('node/4062511758');
    expect(extractFeatureSports(ORIGINAL_21_CANDIDATES[20])).toEqual(['multi']);

    // Point has null preliminary area, NEVER 0
    expect(ORIGINAL_21_CANDIDATES[20].properties.area_m2_preliminar).toBeNull();
  });

  test('supports combined orthogonal filters, faceted options, and empty results', () => {
    const combo = filterFeatures(ALL_26_CANDIDATES, {
      sede: 'VALLECITO',
      sport: 'soccer',
      categoria: 'CANCHA',
    });
    expect(combo).toHaveLength(2);

    const noResults = filterFeatures(ALL_26_CANDIDATES, {
      sede: 'CAMPUS',
      categoria: 'PISCINA',
    });
    expect(noResults).toHaveLength(0);

    const facets = computeFacetOptions(ALL_26_CANDIDATES, { sede: 'CU' }, {
      CAMPUS: 'Campus Universitario',
      CU: 'Ciudadela Universitaria',
      VALLECITO: 'El Vallecito',
    });
    expect(facets.categories.find((c) => c.code === 'PISCINA')?.count).toBe(6);
    expect(facets.sports.find((s) => s.code === 'soccer')?.count).toBe(7);
  });
});

describe('Map rendering deduplication, keys, styles, and OSM policy', () => {
  test('renders every geometry at most ONCE whether pending layer is shown or hidden', () => {
    const grouped = groupByLayer(ORIGINAL_21_CANDIDATES);
    const selectedPending = ORIGINAL_21_CANDIDATES[0];

    // Case 1: pending layer visible + candidate selected -> NO duplicate key!
    const keysWhenShown = collectRenderedKeys(grouped, [], true, false, selectedPending);
    expect(keysWhenShown.length).toBe(new Set(keysWhenShown).size);
    expect(keysWhenShown).toHaveLength(21);

    // Case 2: pending layer hidden + candidate selected -> ONLY selected candidate rendered once!
    const keysWhenHidden = collectRenderedKeys(grouped, [], false, false, selectedPending);
    expect(keysWhenHidden).toEqual([featureKey(selectedPending)]);
  });

  test('uses stable composite keys, differentiated symbology, and official OSM tile URL', () => {
    const confirmedArea: SportsFeature = {
      type: 'Feature',
      geometry: {
        type: 'MultiPolygon',
        coordinates: [
          [
            [
              [-63.195, -17.775],
              [-63.194, -17.775],
              [-63.194, -17.774],
              [-63.195, -17.774],
              [-63.195, -17.775],
            ],
            [
              [-63.1947, -17.7747],
              [-63.1947, -17.7743],
              [-63.1943, -17.7743],
              [-63.1943, -17.7747],
              [-63.1947, -17.7747],
            ],
          ],
        ],
      },
      properties: {
        layer: 'area',
        codigo: 'CU-CANCHA01',
        nombre: 'Cancha Técnica',
        sede: 'CU',
        tipo: 'CANCHA_FUTBOL',
        color: '#1A7F37',
      },
    };
    const pendingSameCode: SportsFeature = {
      ...confirmedArea,
      properties: { ...confirmedArea.properties, layer: 'candidato_pendiente', color: '#D97706' },
    };
    expect(featureKey(confirmedArea)).not.toBe(featureKey(pendingSameCode));
    expect(filterSports([confirmedArea], 'tecnica', 'CU', 'CANCHA_FUTBOL')).toEqual([confirmedArea]);

    const confirmedStyle = styleForFeature(confirmedArea, 'area', false);
    const pendingStyle = styleForFeature(pendingSameCode, 'candidato_pendiente', false);
    expect(confirmedStyle.color).toBe(DEFAULT_COLORS.area);
    expect(pendingStyle.color).toBe(DEFAULT_COLORS.candidato_pendiente);
    expect(pendingStyle.dashArray).toBe('5 5');

    expect(MAP_ATTRIBUTION).toContain('OpenStreetMap');
    expect(DEFAULT_BASEMAP).toBe('osm');
    expect(DEFAULT_TILE_URL).toContain('openstreetmap.org');
    expect(resolveTileConfig({}).url).toBe(DEFAULT_TILE_URL);
    expect(resolveTileConfig({}).referenceUrl).toBeNull();
    expect(DEFAULT_LEGEND.map((l) => l.capa)).toEqual(['area', 'edificio', 'punto_interes', 'via']);
    expect(STATUS_MESSAGES.LOCAL_MODE_FORBIDDEN_IN_PROD).toContain('producción');
    expect(new ApiError('GIS_FILES_MISSING').code).toBe('GIS_FILES_MISSING');
  });

  test('supports OSM default and Esri Dark Gray basemap selector without leaking Esri labels onto OSM', () => {
    expect(BASEMAP_OPTIONS.map((b) => b.id)).toEqual(['osm', 'esri_dark']);

    const osmCfg = resolveTileConfig({}, 'osm');
    expect(osmCfg.url).toBe(DEFAULT_TILE_URL);
    expect(osmCfg.referenceUrl).toBeNull();
    expect(osmCfg.attribution).toContain('OpenStreetMap');
    expect(osmCfg.maxNativeZoom).toBe(19);

    const esriCfg = resolveTileConfig({}, 'esri_dark');
    expect(esriCfg.url).toBe(ESRI_DARK_TILE_URL);
    expect(esriCfg.referenceUrl).toBe(ESRI_DARK_REFERENCE_URL);
    expect(esriCfg.attribution).toContain('Esri');
    expect(esriCfg.maxNativeZoom).toBe(16);

    const customCfg = resolveTileConfig(
      {
        VITE_TILE_URL: 'https://tiles.example.org/{z}/{x}/{y}.png',
        VITE_TILE_ATTRIBUTION: 'Custom Tiles',
      },
      'osm'
    );
    expect(customCfg.url).toBe('https://tiles.example.org/{z}/{x}/{y}.png');
    expect(customCfg.attribution).toBe('Custom Tiles');
    expect(customCfg.referenceUrl).toBeNull();
  });

  test('generates distinct halo keys for equal-length filtered sets so halos never stay stale', () => {
    const setA = [ORIGINAL_21_CANDIDATES[0], ORIGINAL_21_CANDIDATES[1]];
    const setB = [ORIGINAL_21_CANDIDATES[2], ORIGINAL_21_CANDIDATES[3]];
    expect(setA).toHaveLength(2);
    expect(setB).toHaveLength(2);

    const sigA = buildHaloSignature('area', 'osm', setA);
    const sigB = buildHaloSignature('area', 'osm', setB);
    const sigADark = buildHaloSignature('area', 'esri_dark', setA);
    expect(sigA).not.toBe(sigB);
    expect(sigA).not.toBe(sigADark);
  });
});

describe('Sede boundary isolation, unified viewport framing, empty filters, and source separation', () => {
  const BOUNDARIES_3: SportsFeature[] = [
    {
      type: 'Feature',
      id: 'way/165843591',
      geometry: {
        type: 'Polygon',
        coordinates: [[[-63.193, -17.779], [-63.191, -17.779], [-63.191, -17.776], [-63.193, -17.776], [-63.193, -17.779]]],
      },
      properties: {
        layer: 'limite_candidato',
        codigo: 'CAMPUS',
        sede: 'CAMPUS',
        nombre: 'Campus Universitario',
      },
    },
    {
      type: 'Feature',
      id: 'way/326801503',
      geometry: {
        type: 'Polygon',
        coordinates: [[[-63.199, -17.779], [-63.193, -17.779], [-63.193, -17.773], [-63.199, -17.773], [-63.199, -17.779]]],
      },
      properties: {
        layer: 'limite_candidato',
        codigo: 'CU',
        sede: 'CU',
        nombre: 'Ciudadela Universitaria UAGRM',
      },
    },
    {
      type: 'Feature',
      id: 'way/352339564',
      geometry: {
        type: 'Polygon',
        coordinates: [[[-63.149, -17.701], [-63.141, -17.701], [-63.141, -17.695], [-63.149, -17.695], [-63.149, -17.701]]],
      },
      properties: {
        layer: 'limite_candidato',
        codigo: 'VALLECITO',
        sede: 'VALLECITO',
        nombre: 'UAGRM El Vallecito',
      },
    },
  ];

  const SEDES_BBOX = [
    { codigo: 'CAMPUS', bbox: [-63.193, -17.779, -63.191, -17.776] as [number, number, number, number] },
    { codigo: 'CU', bbox: [-63.199, -17.779, -63.193, -17.773] as [number, number, number, number] },
    { codigo: 'VALLECITO', bbox: [-63.149, -17.701, -63.141, -17.695] as [number, number, number, number] },
  ];

  test('filters boundaries strictly to the selected sede and returns all for Ver todas', () => {
    expect(filterBoundariesBySede(BOUNDARIES_3, 'CU').map((b) => b.properties.sede)).toEqual(['CU']);
    expect(filterBoundariesBySede(BOUNDARIES_3, 'CAMPUS').map((b) => b.properties.sede)).toEqual(['CAMPUS']);
    expect(filterBoundariesBySede(BOUNDARIES_3, 'VALLECITO').map((b) => b.properties.sede)).toEqual(['VALLECITO']);
    expect(filterBoundariesBySede(BOUNDARIES_3, '').map((b) => b.properties.sede)).toEqual([
      'CAMPUS',
      'CU',
      'VALLECITO',
    ]);
  });

  test('frames exclusively the selected sede boundary when no facilities match and never zooms to other sedes', () => {
    const vallecitoBoundaries = filterBoundariesBySede(BOUNDARIES_3, 'VALLECITO');
    const vallecitoBasket = filterFeatures(ALL_26_CANDIDATES, {
      sede: 'VALLECITO',
      sport: 'basketball',
    });
    expect(vallecitoBasket).toHaveLength(0);

    const vp = computeViewportForState({
      sede: 'VALLECITO',
      visibleFeatures: vallecitoBasket,
      visibleBoundaries: vallecitoBoundaries,
      sedesWithBbox: SEDES_BBOX,
      hasActiveFilters: true,
    });
    expect(vp).toEqual({
      kind: 'filtered',
      features: [],
      boundaries: vallecitoBoundaries,
    });

    // Facets preserve the user's selected sport with count 0 rather than silently wiping it
    const facets = computeFacetOptions(
      ALL_26_CANDIDATES,
      { sede: 'VALLECITO', sport: 'basketball' },
      { CAMPUS: 'Campus', CU: 'CU', VALLECITO: 'El Vallecito' }
    );
    expect(facets.sports.find((s) => s.code === 'basketball')?.count).toBe(0);
    expect(facets.sports.find((s) => s.code === 'soccer')?.count).toBe(2);

    // "Ver todas" with no filters frames all sedes
    const vpAll = computeViewportForState({
      sede: '',
      visibleFeatures: [],
      visibleBoundaries: BOUNDARIES_3,
      sedesWithBbox: SEDES_BBOX,
      hasActiveFilters: false,
    });
    expect(vpAll?.kind).toBe('all_sedes');
  });

  test('separates OSM, manual digitization, and unique reconciled views without duplicating Estadio', () => {
    const manualEstadio: SportsFeature = {
      type: 'Feature',
      id: 'survey/CU-ESTADIO01',
      geometry: ORIGINAL_21_CANDIDATES[0].geometry,
      properties: {
        layer: 'candidato_pendiente',
        estado_verificacion: 'pendiente',
        codigo: 'CU-ESTADIO01',
        record_id: 'survey/CU-ESTADIO01',
        osm_id: null,
        osm_url: null,
        osm_refs: ['node/4062511758', 'way/250692718'],
        origen_datos: 'digitalizacion_manual',
        reconciliado_unico: true,
        nombre: 'Cancha de Fútbol Estadio Universitario',
        sede: 'CU',
        categoria: 'ESTADIO',
        sports: ['soccer'],
        area_m2_preliminar: 8915.29,
      },
    };
    const osmEstadioPoly: SportsFeature = {
      ...ORIGINAL_21_CANDIDATES[0],
      properties: {
        ...ORIGINAL_21_CANDIDATES[0].properties,
        origen_datos: 'osm',
        reconciliado_unico: false,
      },
    };
    const osmEstadioPt: SportsFeature = {
      ...ORIGINAL_21_CANDIDATES[20],
      properties: {
        ...ORIGINAL_21_CANDIDATES[20].properties,
        origen_datos: 'osm',
        reconciliado_unico: false,
      },
    };
    const campusManualFutsal: SportsFeature = {
      type: 'Feature',
      id: 'survey/CAMPUS-CANCHA02',
      geometry: ORIGINAL_21_CANDIDATES[3].geometry,
      properties: {
        layer: 'candidato_pendiente',
        estado_verificacion: 'pendiente',
        codigo: 'CAMPUS-CANCHA02',
        record_id: 'survey/CAMPUS-CANCHA02',
        origen_datos: 'digitalizacion_manual',
        reconciliado_unico: true,
        nombre: 'Polideportivo — Cancha de Fútbol Sala — Marcelo Quiroga',
        sede: 'CAMPUS',
        categoria: 'CANCHA',
        sports: ['futsal'],
        area_m2_preliminar: 1518.55,
      },
    };
    const pool = [manualEstadio, osmEstadioPoly, osmEstadioPt, campusManualFutsal];

    expect(extractFeatureOrigin(manualEstadio)).toBe('digitalizacion_manual');
    expect(extractFeatureOrigin(osmEstadioPoly)).toBe('osm');

    // Reconciled view returns Estadio ONCE + Campus Futsal (no OSM overlap duplicate)
    const reconciled = filterFeatures(pool, { sourceView: 'reconciled' });
    expect(reconciled.map((f) => f.properties.codigo)).toEqual([
      'CU-ESTADIO01',
      'CAMPUS-CANCHA02',
    ]);

    // OSM-only view keeps strictly OSM geometries
    const osmOnly = filterFeatures(pool, { sourceView: 'osm' });
    expect(osmOnly.map((f) => f.properties.osm_id)).toEqual([
      'way/250692718',
      'node/4062511758',
    ]);

    // Manual-only view + CAMPUS + Futsal combination
    const campusFutsal = filterFeatures(pool, {
      sourceView: 'digitalizacion_manual',
      sede: 'CAMPUS',
      sport: 'futsal',
    });
    expect(campusFutsal.map((f) => f.properties.codigo)).toEqual(['CAMPUS-CANCHA02']);

    // Searching by related OSM ID finds the reconciled manual Estadio too
    expect(filterFeatures(reconciled, { q: '250692718' })).toHaveLength(1);
    expect(filterFeatures(reconciled, { q: 'CU-ESTADIO01' })).toHaveLength(1);

    // Distinct styling for manual vs OSM pending candidates
    expect(styleForFeature(manualEstadio, 'candidato_pendiente', false).color).toBe('#C2410C');
    expect(styleForFeature(osmEstadioPoly, 'candidato_pendiente', false).color).toBe('#D97706');
  });
});

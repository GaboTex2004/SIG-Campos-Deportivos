import { describe, expect, test } from 'vitest';
import { filterSports, groupByLayer } from '../src/shared/utils/filter';
import {
  DEFAULT_LEGEND,
  DEFAULT_TILE_URL,
  OSM_ATTRIBUTION,
  STATUS_MESSAGES,
  resolveTileConfig,
  styleForFeature,
} from '../src/features/map/mapConfig';
import { ApiError } from '../src/shared/api/client';
import type { SportsFeature } from '../src/features/sports/sports.types';

const sampleFeatures: SportsFeature[] = [
  {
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
      nombre: 'Cancha Técnica Principal',
      sede: 'CU',
      tipo: 'CANCHA_FUTBOL',
      color: '#1A7F37',
      area_m2: 5200,
      verificado_en: '2026-12-02',
    },
  },
  {
    type: 'Feature',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [-63.196, -17.775],
          [-63.1955, -17.775],
          [-63.1955, -17.7745],
          [-63.196, -17.7745],
          [-63.196, -17.775],
        ],
      ],
    },
    properties: {
      layer: 'edificio',
      codigo: 'CU-COL01',
      nombre: 'Coliseo Deportivo',
      alias: ['Gimnasio Central'],
      sede: 'CU',
      tipo: 'EDIFICIO_DEPORTIVO',
      uso: 'deportivo',
      pisos: 2,
      ascensor: false,
    },
  },
  {
    type: 'Feature',
    geometry: { type: 'Point', coordinates: [-63.195, -17.7745] },
    properties: {
      layer: 'punto_interes',
      codigo: 'CU-ENT01',
      nombre: 'Acceso Norte',
      sede: 'CU',
      tipo: 'ENTRADA',
      color: '#24292F',
    },
  },
  {
    type: 'Feature',
    geometry: {
      type: 'LineString',
      coordinates: [
        [-63.195, -17.7745],
        [-63.194, -17.7745],
      ],
    },
    properties: {
      layer: 'via',
      codigo: 'CU-V001',
      nombre: 'Sendero Peatonal',
      sede: 'CAMPUS',
      tipo: 'SENDERO',
      categoria: 'peatonal',
      color: '#A0522D',
      longitud_m: 95.2,
    },
  },
];

describe('SIG Deportivo Frontend core logic', () => {
  test('filters share one result set, handle accents, aliases, code and layer', () => {
    expect(filterSports(sampleFeatures, 'tecnica', 'CU', 'CANCHA_FUTBOL')).toEqual([
      sampleFeatures[0],
    ]);
    expect(filterSports(sampleFeatures, 'gimnasio', 'CU', '')).toEqual([
      sampleFeatures[1],
    ]);
    expect(filterSports(sampleFeatures, 'CU-V001', '', '')).toEqual([
      sampleFeatures[3],
    ]);
    expect(filterSports(sampleFeatures, '', '', '', 'punto_interes')).toEqual([
      sampleFeatures[2],
    ]);
    expect(filterSports(sampleFeatures, '', 'OTHER', '')).toEqual([]);
  });

  test('groups MultiPolygon, Polygon, Point and LineString by independent layers while preserving holes', () => {
    const grouped = groupByLayer(sampleFeatures);
    expect(grouped.area).toHaveLength(1);
    expect(grouped.edificio).toHaveLength(1);
    expect(grouped.punto_interes).toHaveLength(1);
    expect(grouped.via).toHaveLength(1);

    // MultiPolygon interior hole ring preserved untouched
    const multi = grouped.area[0].geometry;
    expect(multi.type).toBe('MultiPolygon');
    if (multi.type === 'MultiPolygon') {
      expect(multi.coordinates[0]).toHaveLength(2);
    }
  });

  test('applies catalog colors and distinct styles for layers and selection', () => {
    const areaStyle = styleForFeature(sampleFeatures[0], 'area', false);
    const selectedAreaStyle = styleForFeature(sampleFeatures[0], 'area', true);
    expect(areaStyle.fillColor).toBe('#1A7F37');
    expect(selectedAreaStyle.weight).toBeGreaterThan(areaStyle.weight || 0);

    const viaStyle = styleForFeature(sampleFeatures[3], 'via', false);
    expect(viaStyle.color).toBe('#A0522D');
    expect(viaStyle.dashArray).toBe('6 4');

    // Distinct symbology for pending candidates and candidate boundaries
    const pendingFeature: SportsFeature = {
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [-63.198, -17.774] },
      properties: {
        layer: 'candidato_pendiente',
        codigo: 'node/4062511758',
        osm_id: 'node/4062511758',
        nombre: 'Estadio Universitario',
        sede: 'CU',
      },
    };
    const pendingStyle = styleForFeature(pendingFeature, 'candidato_pendiente', false);
    expect(pendingStyle.color).toBe('#D97706');
    expect(pendingStyle.dashArray).toBe('6 4');
    expect(pendingStyle.color).not.toBe(areaStyle.color);

    const boundaryStyle = styleForFeature(pendingFeature, 'limite_candidato', false);
    expect(boundaryStyle.color).toBe('#6D28D9');
    expect(boundaryStyle.dashArray).toBe('8 6');

    // Search matches OSM ID
    expect(filterSports([...sampleFeatures, pendingFeature], 'node/4062511758', '', '')).toEqual([
      pendingFeature,
    ]);
  });

  test('preserves OpenStreetMap attribution, error messages, and 4-layer legend fallback', () => {
    expect(OSM_ATTRIBUTION).toContain('OpenStreetMap');
    expect(OSM_ATTRIBUTION).toContain('openstreetmap.org/copyright');
    expect(DEFAULT_TILE_URL).toBe('https://tile.openstreetmap.org/{z}/{x}/{y}.png');
    const defaultTile = resolveTileConfig({});
    expect(defaultTile.url).toBe('https://tile.openstreetmap.org/{z}/{x}/{y}.png');
    const customTile = resolveTileConfig({
      VITE_TILE_URL: 'https://tiles.example.org/{z}/{x}/{y}.png',
      VITE_TILE_ATTRIBUTION: 'Custom Provider',
    });
    expect(customTile.url).toBe('https://tiles.example.org/{z}/{x}/{y}.png');
    expect(customTile.attribution).toBe('Custom Provider');
    expect(DEFAULT_LEGEND.map((l) => l.capa)).toEqual([
      'area',
      'edificio',
      'punto_interes',
      'via',
    ]);
    expect(STATUS_MESSAGES.SCHEMA_PENDING).toContain('esquema común');
    expect(STATUS_MESSAGES.DB_NOT_CONFIGURED).toContain('Supabase');
    const err = new ApiError('SCHEMA_PENDING');
    expect(err.code).toBe('SCHEMA_PENDING');
  });
});

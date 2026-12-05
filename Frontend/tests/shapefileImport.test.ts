import { describe, expect, test } from 'vitest';
import {
  addImportedColumn,
  exportImportedToCsv,
  exportImportedToGeoJson,
  normalizeImportedCollections,
  parseShapefileFiles,
  removeImportedFeature,
  updateImportedFeatureAttr,
} from '../src/shared/utils/shapefileImport';
import {
  exportImportedToShapefileZip,
  normalizeDbfFieldNames,
} from '../src/shared/utils/shapefileExport';
import { featureKey } from '../src/shared/utils/filter';
import { DEFAULT_COLORS, styleForFeature } from '../src/features/map/mapConfig';
import type { ShpGeoJson } from 'shpjs';

describe('Client-side Shapefile import helpers', () => {
  test('normalizes valid FeatureCollection preserving all DBF attributes without saving to DB', () => {
    const raw: ShpGeoJson = {
      type: 'FeatureCollection',
      fileName: 'canchas_uagrm',
      features: [
        {
          type: 'Feature',
          geometry: {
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
            CODIGO: 'CU-CANCHA01',
            NOMBRE: 'Cancha Central',
            SEDE: 'CU',
            TIPO: 'CANCHA_FUTBOL',
            AREA_M2: 4200.5,
            EXTRA_COL: 'Valor ArcGIS',
          },
        },
        {
          type: 'Feature',
          // eslint-disable-next-line @typescript-eslint/no-explicit-any
          geometry: null as any,
          properties: { CODIGO: 'VACIO' },
        },
      ],
    };

    const result = normalizeImportedCollections(raw, 'canchas_uagrm');
    expect(result.features).toHaveLength(1);
    expect(result.skippedCount).toBe(1);
    expect(result.warnings).toHaveLength(1);
    expect(result.columns).toEqual([
      'CODIGO',
      'NOMBRE',
      'SEDE',
      'TIPO',
      'AREA_M2',
      'EXTRA_COL',
    ]);

    const feat = result.features[0];
    expect(feat.properties.layer).toBe('capa_importada');
    expect(feat.properties.estado_verificacion).toBe('temporal_importada');
    expect(feat.properties.es_nombre_oficial).toBe(false);
    expect(feat.properties.codigo).toBe('CU-CANCHA01');
    expect(feat.properties.nombre).toBe('Cancha Central');
    expect(feat.properties.area_m2).toBe(4200.5);
    expect(feat.properties.imported_attributes?.EXTRA_COL).toBe('Valor ArcGIS');
    expect(featureKey(feat)).toBe('imported::canchas_uagrm::0::0');

    const dup: ShpGeoJson = {
      type: 'FeatureCollection',
      fileName: 'dup',
      features: [
        { ...raw.features[0], properties: { CODIGO: 'DUP' } },
        { ...raw.features[0], properties: { CODIGO: 'DUP' } },
      ],
    };
    const dupRes = normalizeImportedCollections(dup, 'dup');
    expect(featureKey(dupRes.features[0])).not.toBe(
      featureKey(dupRes.features[1])
    );

    const style = styleForFeature(feat, 'capa_importada', false);
    expect(style.color).toBe(DEFAULT_COLORS.capa_importada);
  });

  test('warns when coordinates look projected (non-WGS84) and supports multi-layer bundles', () => {
    const projected: ShpGeoJson = {
      type: 'FeatureCollection',
      fileName: 'rios_utm',
      features: [
        {
          type: 'Feature',
          geometry: {
            type: 'Point',
            coordinates: [479500, 8034200],
          },
          properties: { RIO: 'Piraí' },
        },
      ],
    };

    const result = normalizeImportedCollections([projected], 'paquete_arcgis');
    expect(result.features).toHaveLength(1);
    expect(result.features[0].properties.nombre).toBe('Piraí');
    expect(result.warnings.some((w) => w.includes('UTM'))).toBe(true);
  });

  test('rejects empty or unsupported file selections with clear messages', async () => {
    await expect(parseShapefileFiles([])).rejects.toThrow(/Selecciona/);

    const badFile = new File(['hola'], 'notas.txt', { type: 'text/plain' });
    await expect(parseShapefileFiles([badFile])).rejects.toThrow(
      /Formato no compatible/
    );
  });

  test('supports GeoJSON import, inline editing, adding columns, deleting rows, and CSV/GeoJSON export', async () => {
    const gjContent = JSON.stringify({
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          geometry: {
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
            CODIGO: 'CU-CANCHA01',
            NOMBRE: 'Cancha Original',
            AREA_M2: 428.92,
          },
        },
        {
          type: 'Feature',
          geometry: {
            type: 'Polygon',
            coordinates: [
              [
                [-63.196, -17.776],
                [-63.195, -17.776],
                [-63.195, -17.775],
                [-63.196, -17.775],
                [-63.196, -17.776],
              ],
            ],
          },
          properties: {
            CODIGO: 'OSM-EXT-01',
            NOMBRE: 'Piscina Vecina',
            AREA_M2: 20,
          },
        },
      ],
    });
    const gjFile = new File([gjContent], 'campos.geojson', {
      type: 'application/geo+json',
    });

    let layer = await parseShapefileFiles([gjFile]);
    expect(layer.features).toHaveLength(2);
    expect(layer.layerName).toBe('campos');

    const firstId = String(layer.features[0].id);
    const secondId = String(layer.features[1].id);

    layer = updateImportedFeatureAttr(layer, firstId, 'NOMBRE', 'Cancha Editada');
    expect(layer.features[0].properties.nombre).toBe('Cancha Editada');
    expect(layer.features[0].properties.imported_attributes?.NOMBRE).toBe(
      'Cancha Editada'
    );

    layer = addImportedColumn(layer, 'CAPACIDAD', '200');
    expect(layer.columns).toContain('CAPACIDAD');
    expect(layer.features[0].properties.imported_attributes?.CAPACIDAD).toBe('200');

    expect(() => addImportedColumn(layer, 'CAPACIDAD')).toThrow(/ya existe/);

    layer = removeImportedFeature(layer, secondId);
    expect(layer.features).toHaveLength(1);

    const csv = exportImportedToCsv(layer);
    expect(csv.startsWith('\uFEFFCODIGO,NOMBRE,AREA_M2,CAPACIDAD')).toBe(true);
    expect(csv).toContain('CU-CANCHA01,Cancha Editada,428.92,200');

    const exportedGj = JSON.parse(exportImportedToGeoJson(layer));
    expect(exportedGj.features).toHaveLength(1);
    expect(exportedGj.features[0].properties.NOMBRE).toBe('Cancha Editada');
  });

  test('exports valid Shapefile (.zip) preserving geometry separation, DBF <=10 chars, CRS and UTF-8 accents', async () => {
    const fieldMap = normalizeDbfFieldNames([
      'CODIGO',
      'NOMBRE_COMPLETO_LARGO',
      'NOMBRE_COMPLETO_OTRO',
      'AREA_M2',
      'DESCRIPCIÓN',
    ]);
    for (const dbfCol of fieldMap.values()) {
      expect(dbfCol.length).toBeLessThanOrEqual(10);
      expect(/^[A-Z0-9_]+$/.test(dbfCol)).toBe(true);
    }
    expect(new Set(fieldMap.values()).size).toBe(5);

    const mixedInput: ShpGeoJson = {
      type: 'FeatureCollection',
      fileName: 'capas_mixtas',
      features: [
        {
          type: 'Feature',
          geometry: {
            type: 'Polygon',
            coordinates: [
              [
                [-63.196, -17.776],
                [-63.194, -17.776],
                [-63.194, -17.774],
                [-63.196, -17.774],
                [-63.196, -17.776],
              ],
              [
                [-63.1955, -17.7755],
                [-63.1955, -17.7745],
                [-63.1945, -17.7745],
                [-63.1945, -17.7755],
                [-63.1955, -17.7755],
              ],
            ],
          },
          properties: {
            CODIGO: 'CU-CANCHA01',
            NOMBRE_INSTALACION: 'Cancha de Fútbol Ñuflo',
            AREA_M2: 4394.8,
          },
        },
        {
          type: 'Feature',
          geometry: {
            type: 'Point',
            coordinates: [-63.195, -17.775],
          },
          properties: {
            CODIGO: 'CU-ENT01',
            NOMBRE_INSTALACION: 'Entrada Principal',
            AREA_M2: '',
          },
        },
        {
          type: 'Feature',
          geometry: {
            type: 'LineString',
            coordinates: [
              [-63.196, -17.775],
              [-63.195, -17.775],
            ],
          },
          properties: {
            CODIGO: 'CU-V001',
            NOMBRE_INSTALACION: 'Sendero Peatonal',
            AREA_M2: '',
          },
        },
      ],
    };

    const normalized = normalizeImportedCollections(mixedInput, 'capas_mixtas');
    const { bytes, exportedLayers, skippedUnsupported } =
      exportImportedToShapefileZip(normalized);

    // Mixed geometries MUST be separated into distinct shapefiles inside the ZIP
    expect(skippedUnsupported).toBe(0);
    expect(exportedLayers).toEqual([
      'capas_mixtas_polygons',
      'capas_mixtas_lines',
      'capas_mixtas_points',
    ]);
    expect(bytes.length).toBeGreaterThan(200);

    // Round-trip validation: re-import the exported ZIP using shpjs!
    const zipFile = new File([new Uint8Array(bytes)], 'capas_mixtas_shp.zip', {
      type: 'application/zip',
    });
    const reimported = await parseShapefileFiles([zipFile]);
    expect(reimported.features).toHaveLength(3);
    const geomTypes = reimported.features.map((f) => f.geometry.type).sort();
    expect(geomTypes).toEqual(['LineString', 'Point', 'Polygon']);

    const polyFeat = reimported.features.find(
      (f) => f.geometry.type === 'Polygon'
    );
    expect(polyFeat?.properties.imported_attributes?.CODIGO).toBe('CU-CANCHA01');
    expect(polyFeat?.properties.imported_attributes?.NOMBRE_INS).toBe(
      'Cancha de Fútbol Ñuflo'
    );
    expect(Number(polyFeat?.properties.imported_attributes?.AREA_M2)).toBeCloseTo(
      4394.8,
      1
    );
  });
});

import type { FeatureCollection, Geometry } from 'geojson';
import getShapefile, { type ShpGeoJson } from 'shpjs';
import type { SportsFeature } from '../../features/sports/sports.types';

export type ImportedShapefileResult = {
  layerName: string;
  features: SportsFeature[];
  columns: string[];
  warnings: string[];
  skippedCount: number;
};

const NAME_KEYS = [
  'nombre',
  'name',
  'nom',
  'nombre_ap_',
  'titulo',
  'title',
  'etiqueta',
  'label',
  'instalacion',
  'cancha',
  'rio',
];

const CODE_KEYS = ['codigo', 'code', 'osm_id', 'id', 'fid', 'gid', 'objectid'];
const SEDE_KEYS = ['sede', 'campus', 'recinto', 'boundary_r', 'boundary_ref'];
const TIPO_KEYS = [
  'tipo',
  'type',
  'categoria',
  'category',
  'sport',
  'deporte',
  'uso',
  'leisure',
];
const MATERIAL_KEYS = ['material', 'superficie', 'surface'];
const AREA_KEYS = ['area_m2', 'area_m2_pr', 'area_m2_preliminar', 'area', 'sup_m2', 'superficie_m2'];
const NOTA_KEYS = ['nota', 'notas', 'notes', 'descrip', 'descripcion', 'description'];

function pickAttribute(
  attrs: Record<string, unknown>,
  candidates: string[]
): unknown {
  const lowerMap = new Map<string, unknown>();
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== null && v !== undefined && String(v).trim() !== '') {
      lowerMap.set(k.toLowerCase(), v);
    }
  }
  for (const key of candidates) {
    if (lowerMap.has(key)) return lowerMap.get(key);
  }
  return undefined;
}

function asOptionalString(val: unknown): string | undefined {
  if (val === null || val === undefined) return undefined;
  const str = String(val).trim();
  return str || undefined;
}

function asOptionalNumber(val: unknown): number | undefined {
  if (typeof val === 'number' && Number.isFinite(val)) return val;
  if (typeof val === 'string' && val.trim()) {
    const parsed = Number(val.replace(',', '.'));
    if (Number.isFinite(parsed)) return parsed;
  }
  return undefined;
}

function syncFeatureFromAttributes(
  feature: SportsFeature,
  attrs: Record<string, unknown>,
  fallbackCode: string,
  fallbackName: string
): SportsFeature {
  const rawCode = asOptionalString(pickAttribute(attrs, CODE_KEYS));
  const rawName = asOptionalString(pickAttribute(attrs, NAME_KEYS));
  const rawTipo = asOptionalString(pickAttribute(attrs, TIPO_KEYS));
  return {
    ...feature,
    properties: {
      ...feature.properties,
      codigo: rawCode || fallbackCode,
      nombre: rawName || rawCode || fallbackName,
      nombre_registrado: rawName || null,
      sede: asOptionalString(pickAttribute(attrs, SEDE_KEYS)) || null,
      tipo: rawTipo || null,
      tipo_nombre: rawTipo || null,
      material: asOptionalString(pickAttribute(attrs, MATERIAL_KEYS)) || null,
      area_m2: asOptionalNumber(pickAttribute(attrs, AREA_KEYS)) ?? null,
      nota: asOptionalString(pickAttribute(attrs, NOTA_KEYS)) || null,
      imported_attributes: attrs,
    },
  };
}

function hasOutOfRangeWgs84(geom: Geometry): boolean {
  const checkCoord = (coord: unknown): boolean => {
    if (!Array.isArray(coord) || coord.length < 2) return false;
    if (typeof coord[0] === 'number' && typeof coord[1] === 'number') {
      return Math.abs(coord[0]) > 180 || Math.abs(coord[1]) > 90;
    }
    return coord.some(checkCoord);
  };
  if (geom.type === 'GeometryCollection') {
    return geom.geometries.some(hasOutOfRangeWgs84);
  }
  return checkCoord(geom.coordinates);
}

/**
 * Normalizes one or more GeoJSON FeatureCollections parsed from a Shapefile or GeoJSON
 * into read-only `capa_importada` features without altering official layers.
 */
export function normalizeImportedCollections(
  rawInput: ShpGeoJson | ShpGeoJson[],
  fallbackLayerName: string,
  initialWarnings: string[] = []
): ImportedShapefileResult {
  const collections = Array.isArray(rawInput) ? rawInput : [rawInput];
  const warnings = [...initialWarnings];
  const columnSet = new Set<string>();
  const features: SportsFeature[] = [];
  let skippedCount = 0;
  let outOfWgs84Range = false;

  collections.forEach((fc: FeatureCollection, colIdx: number) => {
    const subName =
      ((fc as ShpGeoJson).fileName || '').trim() || fallbackLayerName;
    const rawFeatures = Array.isArray(fc?.features) ? fc.features : [];

    rawFeatures.forEach((feat, featIdx) => {
      if (!feat || !feat.geometry) {
        skippedCount += 1;
        return;
      }
      if (hasOutOfRangeWgs84(feat.geometry)) {
        outOfWgs84Range = true;
      }

      const attrs: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(feat.properties || {})) {
        attrs[k] = v;
        columnSet.add(k);
      }

      const baseFeature: SportsFeature = {
        type: 'Feature',
        id: `imported::${subName}::${colIdx}::${featIdx}`,
        geometry: feat.geometry,
        properties: {
          layer: 'capa_importada',
          estado_verificacion: 'temporal_importada',
          es_nombre_oficial: false,
          codigo: `IMP-${colIdx + 1}-${featIdx + 1}`,
          nombre: `Elemento ${featIdx + 1}`,
          geom_type: feat.geometry.type,
          color: '#0D9488',
          procedencia: `Archivo local (${subName}) — solo en memoria del navegador`,
          imported_layer_name: subName,
          imported_attributes: attrs,
        },
      };

      features.push(
        syncFeatureFromAttributes(
          baseFeature,
          attrs,
          `IMP-${colIdx + 1}-${featIdx + 1}`,
          `Elemento ${featIdx + 1}`
        )
      );
    });
  });

  if (features.length === 0) {
    throw new Error(
      'El archivo no contiene geometrías válidas para mostrar en el mapa.'
    );
  }
  if (skippedCount > 0) {
    warnings.push(
      `Se omitieron ${skippedCount} registro(s) sin geometría válida.`
    );
  }
  if (outOfWgs84Range) {
    warnings.push(
      'Hay coordenadas fuera del rango WGS84 (lat/lon). Si la capa está en UTM (ej. Zona 20S), incluye el archivo .prj junto al .shp o dentro del .zip.'
    );
  }

  return {
    layerName: fallbackLayerName,
    features,
    columns: [...columnSet],
    warnings,
    skippedCount,
  };
}

function splitBaseAndExt(fileName: string): { base: string; ext: string } {
  const dot = fileName.lastIndexOf('.');
  if (dot <= 0) return { base: fileName.toLowerCase(), ext: '' };
  return {
    base: fileName.slice(0, dot).toLowerCase(),
    ext: fileName.slice(dot + 1).toLowerCase(),
  };
}

function stripExtension(fileName: string): string {
  const dot = fileName.lastIndexOf('.');
  return dot > 0 ? fileName.slice(0, dot) : fileName;
}

/**
 * Parses `.zip` Shapefile bundles, companion `.shp` + `.dbf` + `.prj` + `.cpg` files,
 * or `.geojson`/`.json` layers strictly inside browser memory.
 */
export async function parseShapefileFiles(
  fileInput: FileList | File[]
): Promise<ImportedShapefileResult> {
  const files = Array.from(fileInput);
  if (files.length === 0) {
    throw new Error(
      'Selecciona un archivo .zip, un conjunto .shp (+ .dbf / .prj) o un .geojson.'
    );
  }

  const zipFile = files.find((f) => splitBaseAndExt(f.name).ext === 'zip');
  if (zipFile) {
    try {
      const buffer = await zipFile.arrayBuffer();
      const parsed = await getShapefile(buffer);
      return normalizeImportedCollections(parsed, stripExtension(zipFile.name));
    } catch (err) {
      const msg = err instanceof Error ? err.message : '';
      if (msg.toLowerCase().includes('no layers')) {
        throw new Error(
          'El archivo .zip no contiene ningún archivo .shp dentro.'
        );
      }
      throw new Error(
        msg || 'No se pudo leer el archivo .zip de Shapefile.'
      );
    }
  }

  const geojsonFile = files.find((f) =>
    ['geojson', 'json'].includes(splitBaseAndExt(f.name).ext)
  );
  if (geojsonFile) {
    const rawText = await geojsonFile.text();
    let parsedJson: unknown;
    try {
      parsedJson = JSON.parse(rawText);
    } catch {
      throw new Error('El archivo GeoJSON no tiene formato JSON válido.');
    }
    const fc = parsedJson as ShpGeoJson;
    if (fc?.type !== 'FeatureCollection' || !Array.isArray(fc.features)) {
      throw new Error(
        'El archivo JSON debe ser un GeoJSON FeatureCollection válido.'
      );
    }
    const layerTitle = stripExtension(geojsonFile.name);
    fc.fileName = layerTitle;
    return normalizeImportedCollections(fc, layerTitle);
  }

  const shpFiles = files.filter((f) => splitBaseAndExt(f.name).ext === 'shp');
  if (shpFiles.length === 0) {
    throw new Error(
      'Formato no compatible. Sube un .zip de ArcGIS, un .geojson, o selecciona al menos el archivo .shp (junto a su .dbf y .prj).'
    );
  }

  const companionGroups = new Map<
    string,
    { shp?: File; dbf?: File; prj?: File; cpg?: File }
  >();
  for (const file of files) {
    const { base, ext } = splitBaseAndExt(file.name);
    if (!['shp', 'dbf', 'prj', 'cpg'].includes(ext)) continue;
    const entry = companionGroups.get(base) || {};
    entry[ext as 'shp' | 'dbf' | 'prj' | 'cpg'] = file;
    companionGroups.set(base, entry);
  }

  const warnings: string[] = [];
  const parsedCollections: ShpGeoJson[] = [];
  let missingDbf = false;
  let missingPrj = false;

  for (const shpFile of shpFiles) {
    const { base } = splitBaseAndExt(shpFile.name);
    const group = companionGroups.get(base) || { shp: shpFile };
    if (!group.dbf) missingDbf = true;
    if (!group.prj) missingPrj = true;

    const [shpBuf, dbfBuf, prjText, cpgText] = await Promise.all([
      shpFile.arrayBuffer(),
      group.dbf ? group.dbf.arrayBuffer() : Promise.resolve(undefined),
      group.prj ? group.prj.text().then((t) => t.trim()) : Promise.resolve(undefined),
      group.cpg ? group.cpg.text().then((t) => t.trim()) : Promise.resolve(undefined),
    ]);

    const parsed = await getShapefile({
      shp: shpBuf,
      dbf: dbfBuf,
      prj: prjText,
      cpg: cpgText,
    });
    const list = Array.isArray(parsed) ? parsed : [parsed];
    for (const fc of list) {
      fc.fileName = stripExtension(shpFile.name);
      parsedCollections.push(fc);
    }
  }

  if (missingDbf) {
    warnings.push(
      'No se seleccionó el archivo .dbf: se mostrarán las geometrías sin su tabla de atributos.'
    );
  }
  if (missingPrj) {
    warnings.push(
      'No se seleccionó el archivo .prj: se asume WGS84 (EPSG:4326). Si estaba en UTM, selecciona también el .prj o sube un .zip.'
    );
  }

  const label =
    shpFiles.length === 1
      ? stripExtension(shpFiles[0].name)
      : `${shpFiles.length} capas Shapefile`;

  return normalizeImportedCollections(parsedCollections, label, warnings);
}

/**
 * Loads the prebuilt combined table (15 digitized polygons + 15 OSM candidates)
 * from static Frontend public data strictly in browser memory.
 */
export async function loadProjectCombinedLayer(): Promise<ImportedShapefileResult> {
  const res = await fetch('/data/campos_deportivos_combinados.geojson');
  if (!res.ok) {
    throw new Error(
      'No se pudo cargar la tabla combinada del proyecto (campos_deportivos_combinados.geojson).'
    );
  }
  const fc = (await res.json()) as ShpGeoJson;
  fc.fileName = 'campos_deportivos_combinados';
  return normalizeImportedCollections(fc, 'campos_deportivos_combinados');
}

export function updateImportedFeatureAttr(
  layer: ImportedShapefileResult,
  featureId: string,
  column: string,
  value: string
): ImportedShapefileResult {
  const nextFeatures = layer.features.map((feat) => {
    if (String(feat.id) !== featureId) return feat;
    const prevAttrs = feat.properties.imported_attributes || {};
    const nextValue: unknown =
      typeof prevAttrs[column] === 'number' && value.trim() !== ''
        ? Number.isFinite(Number(value.replace(',', '.')))
          ? Number(value.replace(',', '.'))
          : value
        : value;
    const nextAttrs = { ...prevAttrs, [column]: nextValue };
    return syncFeatureFromAttributes(
      feat,
      nextAttrs,
      feat.properties.codigo,
      feat.properties.nombre || feat.properties.codigo
    );
  });
  return { ...layer, features: nextFeatures };
}

export function addImportedColumn(
  layer: ImportedShapefileResult,
  rawColumnName: string,
  defaultValue = ''
): ImportedShapefileResult {
  const col = rawColumnName.trim().replace(/\s+/g, '_');
  if (!col) {
    throw new Error('Escribe un nombre válido para la columna.');
  }
  if (layer.columns.some((c) => c.toLowerCase() === col.toLowerCase())) {
    throw new Error(`La columna "${col}" ya existe en la tabla.`);
  }
  const nextFeatures = layer.features.map((feat) => ({
    ...feat,
    properties: {
      ...feat.properties,
      imported_attributes: {
        ...(feat.properties.imported_attributes || {}),
        [col]: defaultValue,
      },
    },
  }));
  return {
    ...layer,
    columns: [...layer.columns, col],
    features: nextFeatures,
  };
}

export function removeImportedFeature(
  layer: ImportedShapefileResult,
  featureId: string
): ImportedShapefileResult {
  return {
    ...layer,
    features: layer.features.filter((f) => String(f.id) !== featureId),
  };
}

function escapeCsvCell(val: unknown): string {
  if (val === null || val === undefined) return '';
  const str = String(val);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function exportImportedToCsv(layer: ImportedShapefileResult): string {
  const cols =
    layer.columns.length > 0 ? layer.columns : ['CODIGO', 'NOMBRE'];
  const header = cols.map(escapeCsvCell).join(',');
  const lines = layer.features.map((f) => {
    const attrs = f.properties.imported_attributes || {};
    if (layer.columns.length === 0) {
      return [
        escapeCsvCell(f.properties.codigo),
        escapeCsvCell(f.properties.nombre),
      ].join(',');
    }
    return cols.map((col) => escapeCsvCell(attrs[col])).join(',');
  });
  return `\uFEFF${[header, ...lines].join('\r\n')}\r\n`;
}

export function exportImportedToGeoJson(layer: ImportedShapefileResult): string {
  const fc = {
    type: 'FeatureCollection',
    name: `${layer.layerName}_editado`,
    crs: 'EPSG:4326',
    features: layer.features.map((f) => ({
      type: 'Feature',
      id: f.properties.codigo,
      properties: { ...(f.properties.imported_attributes || {}) },
      geometry: f.geometry,
    })),
  };
  return JSON.stringify(fc, null, 2);
}

/**
 * Pure client-side Esri Shapefile (.shp + .shx + .dbf + .prj + .cpg) + ZIP exporter.
 *
 * - Zero external dependencies (strictly binary DataView + PKZIP Store + CRC32).
 * - Never mixes geometry types in one Shapefile: separates Points, PolyLines and Polygons
 *   into distinct layer files inside the exported .zip.
 * - Enforces the 10-character ASCII DBF column limit (deduplicated deterministically).
 * - Encodes text fields in UTF-8 (matching .cpg = "UTF-8") with exact byte-length padding
 *   so Spanish accents (á, é, í, ó, ú, ñ) never shift DBF column boundaries.
 * - Writes standard WGS 84 (EPSG:4326) .prj WKT.
 */

import type { Geometry, Position } from 'geojson';
import type { SportsFeature } from '../../features/sports/sports.types';
import type { ImportedShapefileResult } from './shapefileImport';

const WGS84_PRJ =
  'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_84",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]';

const TEXT_ENCODER = new TextEncoder();

type GeomBucket = 'points' | 'lines' | 'polygons';

type NormalizedField = {
  sourceKey: string;
  dbfName: string;
  type: 'C' | 'N';
  length: number;
  decimals: number;
};

function sanitizeBaseName(name: string): string {
  const ascii = name
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^A-Za-z0-9_-]+/g, '_')
    .replace(/^_+|_+$/g, '');
  return (ascii || 'capa_exportada').slice(0, 48);
}

export function normalizeDbfFieldNames(columns: string[]): Map<string, string> {
  const used = new Set<string>();
  const mapping = new Map<string, string>();

  for (const col of columns) {
    let base = col
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^A-Za-z0-9_]/g, '_')
      .toUpperCase()
      .replace(/^_+/, '');
    if (!base || /^[0-9]/.test(base)) {
      base = `F_${base || 'COL'}`;
    }
    let candidate = base.slice(0, 10);
    let suffix = 1;
    while (used.has(candidate)) {
      const tag = String(suffix);
      candidate = `${base.slice(0, 10 - tag.length)}${tag}`;
      suffix += 1;
    }
    used.add(candidate);
    mapping.set(col, candidate);
  }
  return mapping;
}

function classifyGeometry(geom: Geometry): GeomBucket | null {
  if (geom.type === 'Point') return 'points';
  if (geom.type === 'LineString' || geom.type === 'MultiLineString') return 'lines';
  if (geom.type === 'Polygon' || geom.type === 'MultiPolygon') return 'polygons';
  return null;
}

function ringSignedArea(ring: Position[]): number {
  let area = 0;
  for (let i = 0; i < ring.length - 1; i += 1) {
    area += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
  }
  return area / 2;
}

function closeRing(ring: Position[]): Position[] {
  if (ring.length === 0) return ring;
  const first = ring[0];
  const last = ring[ring.length - 1];
  if (first[0] === last[0] && first[1] === last[1]) return ring;
  return [...ring, first];
}

function orientRing(ring: Position[], clockwise: boolean): Position[] {
  const closed = closeRing(ring);
  const area = ringSignedArea(closed);
  // Shoelace area < 0 is clockwise in lon/lat; Esri Shapefile requires CW outer, CCW holes
  const isClockwise = area < 0;
  if (isClockwise !== clockwise) {
    return [...closed].reverse();
  }
  return closed;
}

function extractParts(geom: Geometry, bucket: GeomBucket): Position[][] {
  if (bucket === 'lines') {
    if (geom.type === 'LineString') return [geom.coordinates];
    if (geom.type === 'MultiLineString') return geom.coordinates;
    return [];
  }
  if (bucket === 'polygons') {
    if (geom.type === 'Polygon') {
      return geom.coordinates.map((ring, idx) => orientRing(ring, idx === 0));
    }
    if (geom.type === 'MultiPolygon') {
      const rings: Position[][] = [];
      for (const poly of geom.coordinates) {
        poly.forEach((ring, idx) => {
          rings.push(orientRing(ring, idx === 0));
        });
      }
      return rings;
    }
  }
  return [];
}

function computeBBox(points: Position[]): [number, number, number, number] {
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const pt of points) {
    if (pt[0] < minX) minX = pt[0];
    if (pt[1] < minY) minY = pt[1];
    if (pt[0] > maxX) maxX = pt[0];
    if (pt[1] > maxY) maxY = pt[1];
  }
  return [minX, minY, maxX, maxY];
}

function writeShapefileHeader(
  view: DataView,
  fileLengthWords: number,
  shapeType: number,
  bbox: [number, number, number, number]
) {
  view.setInt32(0, 9994, false); // File code (big-endian)
  view.setInt32(24, fileLengthWords, false); // Length in 16-bit words (big-endian)
  view.setInt32(28, 1000, true); // Version (little-endian)
  view.setInt32(32, shapeType, true); // Shape type
  view.setFloat64(36, bbox[0], true); // Xmin
  view.setFloat64(44, bbox[1], true); // Ymin
  view.setFloat64(52, bbox[2], true); // Xmax
  view.setFloat64(60, bbox[3], true); // Ymax
}

function buildShpAndShx(
  features: SportsFeature[],
  bucket: GeomBucket
): { shp: Uint8Array; shx: Uint8Array } {
  const shapeType = bucket === 'points' ? 1 : bucket === 'lines' ? 3 : 5;
  const records: Uint8Array[] = [];
  const allPoints: Position[] = [];

  for (const feat of features) {
    if (bucket === 'points' && feat.geometry.type === 'Point') {
      const [x, y] = feat.geometry.coordinates;
      allPoints.push([x, y]);
      const rec = new Uint8Array(20);
      const v = new DataView(rec.buffer);
      v.setInt32(0, shapeType, true);
      v.setFloat64(4, x, true);
      v.setFloat64(12, y, true);
      records.push(rec);
    } else {
      const parts = extractParts(feat.geometry, bucket).filter(
        (ring) => ring.length >= (bucket === 'polygons' ? 4 : 2)
      );
      const flatPoints = parts.flat();
      allPoints.push(...flatPoints);
      const recBBox = computeBBox(flatPoints);
      const numParts = parts.length;
      const numPoints = flatPoints.length;
      const recLen = 44 + numParts * 4 + numPoints * 16;
      const rec = new Uint8Array(recLen);
      const v = new DataView(rec.buffer);
      v.setInt32(0, shapeType, true);
      v.setFloat64(4, recBBox[0], true);
      v.setFloat64(12, recBBox[1], true);
      v.setFloat64(20, recBBox[2], true);
      v.setFloat64(28, recBBox[3], true);
      v.setInt32(36, numParts, true);
      v.setInt32(40, numPoints, true);

      let offset = 44;
      let pointIdx = 0;
      for (const part of parts) {
        v.setInt32(offset, pointIdx, true);
        offset += 4;
        pointIdx += part.length;
      }
      for (const pt of flatPoints) {
        v.setFloat64(offset, pt[0], true);
        v.setFloat64(offset + 8, pt[1], true);
        offset += 16;
      }
      records.push(rec);
    }
  }

  const globalBBox = computeBBox(allPoints);
  const shpSize = 100 + records.reduce((acc, rec) => acc + 8 + rec.length, 0);
  const shxSize = 100 + records.length * 8;

  const shp = new Uint8Array(shpSize);
  const shpView = new DataView(shp.buffer);
  writeShapefileHeader(shpView, shpSize / 2, shapeType, globalBBox);

  const shx = new Uint8Array(shxSize);
  const shxView = new DataView(shx.buffer);
  writeShapefileHeader(shxView, shxSize / 2, shapeType, globalBBox);

  let shpOffset = 100;
  let shxOffset = 100;
  records.forEach((rec, idx) => {
    const contentWords = rec.length / 2;
    shxView.setInt32(shxOffset, shpOffset / 2, false);
    shxView.setInt32(shxOffset + 4, contentWords, false);
    shxOffset += 8;

    shpView.setInt32(shpOffset, idx + 1, false); // 1-based record number
    shpView.setInt32(shpOffset + 4, contentWords, false);
    shp.set(rec, shpOffset + 8);
    shpOffset += 8 + rec.length;
  });

  return { shp, shx };
}

function buildDbf(features: SportsFeature[], columns: string[]): Uint8Array {
  const effectiveCols = columns.length > 0 ? columns : ['CODIGO', 'NOMBRE'];
  const nameMap = normalizeDbfFieldNames(effectiveCols);

  const rawRows = features.map((f) => {
    const attrs = f.properties.imported_attributes || {};
    if (columns.length === 0) {
      return { CODIGO: f.properties.codigo, NOMBRE: f.properties.nombre || '' };
    }
    return attrs;
  });

  const fields: NormalizedField[] = effectiveCols.map((col) => {
    const dbfName = nameMap.get(col) || 'COL';
    const values = rawRows
      .map((r) => r[col])
      .filter((v) => v !== null && v !== undefined && String(v).trim() !== '');

    const allNumeric =
      values.length > 0 &&
      values.every(
        (v) =>
          (typeof v === 'number' && Number.isFinite(v)) ||
          (typeof v === 'string' && /^-?\d+(\.\d+)?$/.test(v.trim()))
      );

    if (allNumeric) {
      let hasDecimals = false;
      let maxLen = 10;
      for (const v of values) {
        const num = Number(v);
        if (!Number.isInteger(num)) hasDecimals = true;
        maxLen = Math.max(maxLen, num.toFixed(hasDecimals ? 2 : 0).length + 2);
      }
      return {
        sourceKey: col,
        dbfName,
        type: 'N',
        length: Math.min(18, Math.max(10, maxLen)),
        decimals: hasDecimals ? 2 : 0,
      };
    }

    let maxBytes = 16;
    for (const v of values) {
      const encoded = TEXT_ENCODER.encode(String(v));
      if (encoded.length > maxBytes) maxBytes = encoded.length;
    }
    return {
      sourceKey: col,
      dbfName,
      type: 'C',
      length: Math.min(254, Math.max(16, maxBytes)),
      decimals: 0,
    };
  });

  const headerLength = 32 + fields.length * 32 + 1;
  const recordLength = 1 + fields.reduce((acc, f) => acc + f.length, 0);
  const totalSize = headerLength + rawRows.length * recordLength + 1;

  const dbf = new Uint8Array(totalSize);
  const view = new DataView(dbf.buffer);
  const now = new Date();

  dbf[0] = 0x03; // dBASE III+ without memo
  dbf[1] = Math.max(0, now.getFullYear() - 1900);
  dbf[2] = now.getMonth() + 1;
  dbf[3] = now.getDate();
  view.setUint32(4, rawRows.length, true);
  view.setUint16(8, headerLength, true);
  view.setUint16(10, recordLength, true);
  dbf[29] = 0x00; // Code page specified via .cpg UTF-8

  let pos = 32;
  for (const field of fields) {
    const nameBytes = TEXT_ENCODER.encode(field.dbfName.slice(0, 10));
    dbf.set(nameBytes, pos);
    dbf[pos + 11] = field.type.charCodeAt(0);
    dbf[pos + 16] = field.length;
    dbf[pos + 17] = field.decimals;
    pos += 32;
  }
  dbf[pos] = 0x0d; // Header terminator
  pos += 1;

  for (const row of rawRows) {
    dbf[pos] = 0x20; // Active record flag
    pos += 1;
    for (const field of fields) {
      const val = row[field.sourceKey];
      dbf.fill(0x20, pos, pos + field.length); // Space-pad
      if (val !== null && val !== undefined && String(val).trim() !== '') {
        if (field.type === 'N') {
          const formatted = Number(val)
            .toFixed(field.decimals)
            .slice(0, field.length);
          const bytes = TEXT_ENCODER.encode(formatted);
          // Right-align numeric DBF fields
          dbf.set(bytes, pos + Math.max(0, field.length - bytes.length));
        } else {
          let bytes = TEXT_ENCODER.encode(String(val));
          if (bytes.length > field.length) {
            // Trim cleanly without splitting multi-byte UTF-8 sequences
            let end = field.length;
            while (end > 0 && (bytes[end] & 0xc0) === 0x80) {
              end -= 1;
            }
            bytes = bytes.slice(0, end);
          }
          dbf.set(bytes, pos);
        }
      }
      pos += field.length;
    }
  }
  dbf[pos] = 0x1a; // EOF marker
  return dbf;
}

// Standard IEEE 802.3 CRC32 table for ZIP integrity
const CRC32_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let i = 0; i < 256; i += 1) {
    let c = i;
    for (let k = 0; k < 8; k += 1) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    }
    table[i] = c >>> 0;
  }
  return table;
})();

function crc32(data: Uint8Array): number {
  let crc = 0xffffffff;
  for (let i = 0; i < data.length; i += 1) {
    crc = CRC32_TABLE[(crc ^ data[i]) & 0xff] ^ (crc >>> 8);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

type ZipEntry = { name: string; data: Uint8Array };

function buildStoreZip(entries: ZipEntry[]): Uint8Array {
  const localParts: Uint8Array[] = [];
  const centralParts: Uint8Array[] = [];
  let offset = 0;

  for (const entry of entries) {
    const nameBytes = TEXT_ENCODER.encode(entry.name);
    const crc = crc32(entry.data);
    const size = entry.data.length;

    const localHeader = new Uint8Array(30 + nameBytes.length);
    const lv = new DataView(localHeader.buffer);
    lv.setUint32(0, 0x04034b50, true); // Local file header signature
    lv.setUint16(4, 20, true); // Version needed
    lv.setUint16(6, 0x0800, true); // UTF-8 filename flag
    lv.setUint16(8, 0, true); // Compression: 0 (store)
    lv.setUint32(14, crc, true);
    lv.setUint32(18, size, true);
    lv.setUint32(22, size, true);
    lv.setUint16(26, nameBytes.length, true);
    localHeader.set(nameBytes, 30);

    const centralHeader = new Uint8Array(46 + nameBytes.length);
    const cv = new DataView(centralHeader.buffer);
    cv.setUint32(0, 0x02014b50, true); // Central directory signature
    cv.setUint16(4, 20, true);
    cv.setUint16(6, 20, true);
    cv.setUint16(8, 0x0800, true); // UTF-8 filename flag
    cv.setUint16(10, 0, true); // Store
    cv.setUint32(16, crc, true);
    cv.setUint32(20, size, true);
    cv.setUint32(24, size, true);
    cv.setUint16(28, nameBytes.length, true);
    cv.setUint32(42, offset, true);
    centralHeader.set(nameBytes, 46);

    localParts.push(localHeader, entry.data);
    centralParts.push(centralHeader);
    offset += localHeader.length + entry.data.length;
  }

  const centralSize = centralParts.reduce((acc, p) => acc + p.length, 0);
  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true); // End of central directory signature
  ev.setUint16(8, entries.length, true);
  ev.setUint16(10, entries.length, true);
  ev.setUint32(12, centralSize, true);
  ev.setUint32(16, offset, true);

  const totalSize = offset + centralSize + eocd.length;
  const out = new Uint8Array(totalSize);
  let cursor = 0;
  for (const part of [...localParts, ...centralParts, eocd]) {
    out.set(part, cursor);
    cursor += part.length;
  }
  return out;
}

/**
 * Exports an in-memory imported/edited layer to a complete ArcGIS/QGIS-compatible Shapefile ZIP
 * (.shp, .shx, .dbf, .prj, .cpg) separated by geometry type without ever mixing types.
 */
export function exportImportedToShapefileZip(
  layer: ImportedShapefileResult
): { bytes: Uint8Array; exportedLayers: string[]; skippedUnsupported: number } {
  if (!layer.features.length) {
    throw new Error('No hay registros disponibles para exportar a Shapefile.');
  }

  const buckets: Record<GeomBucket, SportsFeature[]> = {
    polygons: [],
    lines: [],
    points: [],
  };
  let skippedUnsupported = 0;

  for (const feat of layer.features) {
    const bucket = classifyGeometry(feat.geometry);
    if (!bucket) {
      skippedUnsupported += 1;
      continue;
    }
    buckets[bucket].push(feat);
  }

  const nonEmptyBuckets = (
    ['polygons', 'lines', 'points'] as GeomBucket[]
  ).filter((b) => buckets[b].length > 0);

  if (nonEmptyBuckets.length === 0) {
    throw new Error(
      'No hay geometrías compatibles (Point, LineString, Polygon o MultiPolygon) para exportar a Shapefile.'
    );
  }

  const baseName = sanitizeBaseName(layer.layerName);
  const prjBytes = TEXT_ENCODER.encode(WGS84_PRJ);
  const cpgBytes = TEXT_ENCODER.encode('UTF-8');
  const entries: ZipEntry[] = [];
  const exportedLayers: string[] = [];

  for (const bucket of nonEmptyBuckets) {
    const stem =
      nonEmptyBuckets.length === 1 ? baseName : `${baseName}_${bucket}`;
    const feats = buckets[bucket];
    const { shp, shx } = buildShpAndShx(feats, bucket);
    const dbf = buildDbf(feats, layer.columns);

    entries.push(
      { name: `${stem}.shp`, data: shp },
      { name: `${stem}.shx`, data: shx },
      { name: `${stem}.dbf`, data: dbf },
      { name: `${stem}.prj`, data: prjBytes },
      { name: `${stem}.cpg`, data: cpgBytes }
    );
    exportedLayers.push(stem);
  }

  const readme = [
    'EXPORTACION DE TRABAJO DESDE NAVEGADOR — SIG DEPORTIVO UAGRM (GRUPO 18)',
    '======================================================================',
    `Capa origen: ${layer.layerName}`,
    'Estado: TABLA DE TRABAJO TEMPORAL / PRELIMINAR (no constituye dato confirmado oficial).',
    'CRS: WGS 84 (EPSG:4326) · Codificacion: UTF-8 (.cpg incluido).',
    `Capas exportadas (sin mezclar tipos geometricos): ${exportedLayers.join(', ')}.`,
  ].join('\r\n');
  entries.push({
    name: 'LEEME_EXPORTACION_PRELIMINAR.txt',
    data: TEXT_ENCODER.encode(readme),
  });

  return {
    bytes: buildStoreZip(entries),
    exportedLayers,
    skippedUnsupported,
  };
}

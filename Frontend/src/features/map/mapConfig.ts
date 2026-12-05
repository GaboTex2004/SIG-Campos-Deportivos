import type { LayerKind, LegendItem, SportsFeature } from '../sports/sports.types';
import { featureKey } from '../../shared/utils/filter';

/**
 * Apple-Maps-like night canvas built on the key-free Esri Dark Gray Canvas.
 * The reference overlay adds roads and labels on top of the same basemap.
 * VITE_TILE_URL / VITE_TILE_ATTRIBUTION still override it for deployments.
 */
export const DEFAULT_TILE_URL =
  'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}';

export const DEFAULT_REFERENCE_URL =
  'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}';

export const MAP_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> &middot; Tiles &copy; <a href="https://www.esri.com/" target="_blank" rel="noopener noreferrer">Esri</a>';

export const UAGRM_CENTER: [number, number] = [-17.775, -63.19];

export type TileConfig = {
  url: string;
  attribution: string;
  maxZoom: number;
  maxNativeZoom: number;
  subdomains: string;
  referenceUrl: string | null;
};

export function resolveTileConfig(env?: {
  VITE_TILE_URL?: string;
  VITE_TILE_ATTRIBUTION?: string;
}): TileConfig {
  const customUrl = env?.VITE_TILE_URL?.trim();
  const customAttr = env?.VITE_TILE_ATTRIBUTION?.trim();
  return {
    url: customUrl || DEFAULT_TILE_URL,
    attribution: customAttr || MAP_ATTRIBUTION,
    maxZoom: 19,
    maxNativeZoom: 16,
    subdomains: 'abc',
    referenceUrl: customUrl ? null : DEFAULT_REFERENCE_URL,
  };
}

/**
 * Spectral accents tuned for a near-black basemap: bright enough to read at
 * 18% fill opacity, muted enough to stay behind the interface.
 */
export const DEFAULT_COLORS: Record<LayerKind, string> = {
  area: '#45E0BE',
  edificio: '#6EA8FF',
  punto_interes: '#FFB454',
  via: '#B69BFF',
  candidato_pendiente: '#FF9F45',
  limite_candidato: '#8B7BFF',
  capa_importada: '#56D6F2',
};

export const DEFAULT_LEGEND: LegendItem[] = [
  {
    capa: 'area',
    categoria: 'Campos deportivos',
    color: DEFAULT_COLORS.area,
    tipos: [{ codigo: 'DEPORTIVO', nombre: 'Canchas abiertas y piscinas' }],
  },
  {
    capa: 'edificio',
    categoria: 'Edificios deportivos',
    color: DEFAULT_COLORS.edificio,
    tipos: [{ codigo: 'EDIFICIO_DEPORTIVO', nombre: 'Coliseos y gimnasios' }],
  },
  {
    capa: 'punto_interes',
    categoria: 'Accesos y servicios',
    color: DEFAULT_COLORS.punto_interes,
    tipos: [{ codigo: 'ENTRADA', nombre: 'Entradas y puntos de interés' }],
  },
  {
    capa: 'via',
    categoria: 'Senderos y vías',
    color: DEFAULT_COLORS.via,
    tipos: [{ codigo: 'SENDERO', nombre: 'Senderos peatonales y accesos' }],
  },
];

export const STATUS_MESSAGES: Record<string, string> = {
  DB_NOT_CONFIGURED:
    'Base de datos no configurada. El mapa está disponible; aún no hay conexión con Supabase.',
  DB_UNAVAILABLE:
    'Error de conexión con la base de datos. Intenta nuevamente.',
  DB_CONFIGURATION_ERROR:
    'La configuración de la base de datos necesita revisión.',
  SCHEMA_PENDING:
    'El esquema propio está pendiente de instalación en Supabase. Las capas oficiales aún no están disponibles.',
  GIS_FILES_MISSING:
    'No se encontraron archivos derivados GIS para el modo local. Ejecuta el pipeline GIS primero.',
  GIS_FILES_INVALID:
    'Un archivo derivado GIS local no pudo leerse correctamente.',
  LOCAL_MODE_FORBIDDEN_IN_PROD:
    'El modo de trabajo local GeoJSON está deshabilitado en producción.',
  SERVER_ERROR: 'Error del servidor. Intenta nuevamente.',
  NETWORK_ERROR: 'No se pudo conectar con el servidor.',
};

export type VectorStyle = {
  color: string;
  fillColor?: string;
  weight: number;
  opacity?: number;
  fillOpacity?: number;
  dashArray?: string;
};

export function styleForFeature(
  feature: SportsFeature,
  layerKind: LayerKind,
  isSelected: boolean
): VectorStyle {
  const color = DEFAULT_COLORS[layerKind];

  if (layerKind === 'limite_candidato') {
    return {
      color: isSelected ? '#D9D4FF' : color,
      fillColor: '#8B7BFF',
      weight: isSelected ? 2.5 : 1.4,
      opacity: 0.85,
      fillOpacity: isSelected ? 0.09 : 0.035,
      dashArray: '6 8',
    };
  }

  if (layerKind === 'candidato_pendiente') {
    return {
      color: isSelected ? '#FFE6C7' : color,
      fillColor: '#FF9F45',
      weight: isSelected ? 2.8 : 1.6,
      opacity: 0.92,
      fillOpacity: isSelected ? 0.3 : 0.12,
      dashArray: isSelected ? undefined : '5 5',
    };
  }

  if (layerKind === 'capa_importada') {
    return {
      color: isSelected ? '#E3FCFF' : color,
      fillColor: '#22D3EE',
      weight: isSelected ? 3 : 1.8,
      opacity: 0.95,
      fillOpacity: isSelected ? 0.32 : 0.14,
    };
  }

  if (layerKind === 'via') {
    return {
      color: isSelected ? '#F1EBFF' : color,
      fillColor: color,
      weight: isSelected ? 4 : 2.6,
      opacity: 0.95,
      fillOpacity: 0,
      dashArray: feature.properties.categoria === 'peatonal' ? '7 5' : undefined,
    };
  }

  if (layerKind === 'edificio') {
    return {
      color: isSelected ? '#F2F8FF' : color,
      fillColor: '#6EA8FF',
      weight: isSelected ? 3 : 1.8,
      opacity: 0.95,
      fillOpacity: isSelected ? 0.32 : 0.16,
    };
  }

  return {
    color: isSelected ? '#F0FFFB' : color,
    fillColor: '#45E0BE',
    weight: isSelected ? 3 : 1.8,
    opacity: 0.95,
    fillOpacity: isSelected ? 0.36 : 0.18,
  };
}

/** Soft canvas halo painted under the polygon layers to fake a glow. */
export function haloStyle(layerKind: LayerKind): VectorStyle {
  const color = DEFAULT_COLORS[layerKind];
  return {
    color,
    fillColor: color,
    weight: 10,
    opacity: 0.1,
    fillOpacity: 0.055,
  };
}

export type ViewportCommandPayload =
  | { kind: 'selected'; feature: SportsFeature }
  | { kind: 'sede'; bbox: [number, number, number, number] }
  | { kind: 'all_sedes'; bboxes: [number, number, number, number][] }
  | {
      kind: 'filtered';
      features: SportsFeature[];
      boundaries: SportsFeature[];
    };

export type ViewportCommand = ViewportCommandPayload & { seq: number };

/**
 * Computes rendered feature groups guaranteeing ZERO duplicate rendering of any geometry.
 * If the pending layer is visible, a selected pending candidate is rendered only once inside
 * that layer. Only when the pending layer is hidden is the selected pending feature rendered
 * as an isolated highlight.
 */
export function selectRenderedPending(
  pendingFeatures: SportsFeature[],
  showPendingLayer: boolean,
  selected: SportsFeature | null
): { layerFeatures: SportsFeature[]; isolatedSelected: SportsFeature | null } {
  if (showPendingLayer) {
    return { layerFeatures: pendingFeatures, isolatedSelected: null };
  }
  if (selected && selected.properties.layer === 'candidato_pendiente') {
    return { layerFeatures: [], isolatedSelected: selected };
  }
  return { layerFeatures: [], isolatedSelected: null };
}

export function collectRenderedKeys(
  layers: Record<LayerKind, SportsFeature[]>,
  boundaries: SportsFeature[],
  showPendingLayer: boolean,
  showBoundariesLayer: boolean,
  selected: SportsFeature | null
): string[] {
  const keys: string[] = [];
  for (const lyr of ['area', 'edificio', 'punto_interes', 'via'] as LayerKind[]) {
    for (const f of layers[lyr]) keys.push(featureKey(f));
  }
  if (showBoundariesLayer) {
    for (const b of boundaries) keys.push(featureKey(b));
  }
  const { layerFeatures, isolatedSelected } = selectRenderedPending(
    layers.candidato_pendiente,
    showPendingLayer,
    selected
  );
  for (const f of layerFeatures) keys.push(featureKey(f));
  if (isolatedSelected) keys.push(featureKey(isolatedSelected));
  return keys;
}

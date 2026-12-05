import type { LayerKind, LegendItem, SportsFeature } from '../sports/sports.types';
import { featureKey } from '../../shared/utils/filter';

export type BasemapId = 'osm' | 'esri_dark';

export const DEFAULT_BASEMAP: BasemapId = 'osm';

export const DEFAULT_TILE_URL =
  'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

export const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors';

export const ESRI_DARK_TILE_URL =
  'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}';

export const ESRI_DARK_REFERENCE_URL =
  'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}';

export const ESRI_DARK_ATTRIBUTION =
  'Tiles &copy; <a href="https://www.esri.com/" target="_blank" rel="noopener noreferrer">Esri</a> &middot; &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a>';

export const MAP_ATTRIBUTION = OSM_ATTRIBUTION;

export const BASEMAP_OPTIONS: {
  id: BasemapId;
  label: string;
  shortLabel: string;
  note: string;
}[] = [
  {
    id: 'osm',
    label: 'OpenStreetMap',
    shortLabel: 'OSM',
    note: 'Predeterminado · compatible con todos los grupos',
  },
  {
    id: 'esri_dark',
    label: 'Esri Dark Gray',
    shortLabel: 'Oscuro',
    note: 'Lienzo oscuro con etiquetas de referencia Esri',
  },
];

export const UAGRM_CENTER: [number, number] = [-17.775, -63.19];

export type TileConfig = {
  id: BasemapId;
  label: string;
  url: string;
  attribution: string;
  maxZoom: number;
  maxNativeZoom: number;
  subdomains: string;
  referenceUrl: string | null;
};

export function resolveTileConfig(
  env?: {
    VITE_TILE_URL?: string;
    VITE_TILE_ATTRIBUTION?: string;
  },
  basemap: BasemapId = DEFAULT_BASEMAP
): TileConfig {
  const customUrl = env?.VITE_TILE_URL?.trim();
  const customAttr = env?.VITE_TILE_ATTRIBUTION?.trim();

  if (basemap === 'esri_dark') {
    return {
      id: 'esri_dark',
      label: 'Esri Dark Gray',
      url: ESRI_DARK_TILE_URL,
      attribution: ESRI_DARK_ATTRIBUTION,
      maxZoom: 19,
      maxNativeZoom: 16,
      subdomains: 'abc',
      referenceUrl: ESRI_DARK_REFERENCE_URL,
    };
  }

  // OpenStreetMap default (or explicit VITE_TILE_URL override); NEVER attaches Esri reference labels.
  return {
    id: 'osm',
    label: customUrl ? 'Mapa base personalizado' : 'OpenStreetMap',
    url: customUrl || DEFAULT_TILE_URL,
    attribution: customAttr || OSM_ATTRIBUTION,
    maxZoom: 19,
    maxNativeZoom: 19,
    subdomains: 'abc',
    referenceUrl: null,
  };
}

/**
 * High-contrast layer accents readable over both OpenStreetMap (light) and Esri Dark Gray.
 */
export const DEFAULT_COLORS: Record<LayerKind, string> = {
  area: '#16A34A',
  edificio: '#2563EB',
  punto_interes: '#F59E0B',
  via: '#9333EA',
  candidato_pendiente: '#D97706',
  limite_candidato: '#7C3AED',
  capa_importada: '#0891B2',
};

const DARK_BASEMAP_COLORS: Record<LayerKind, string> = {
  area: '#45E0BE',
  edificio: '#6EA8FF',
  punto_interes: '#FFB454',
  via: '#B69BFF',
  candidato_pendiente: '#FF9F45',
  limite_candidato: '#8B7BFF',
  capa_importada: '#56D6F2',
};

export function layerAccentColor(
  layerKind: LayerKind,
  basemap: BasemapId = DEFAULT_BASEMAP,
  isManualPending = false
): string {
  if (layerKind === 'candidato_pendiente' && isManualPending) {
    return basemap === 'esri_dark' ? '#FF7849' : '#C2410C';
  }
  return basemap === 'esri_dark'
    ? DARK_BASEMAP_COLORS[layerKind]
    : DEFAULT_COLORS[layerKind];
}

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
  isSelected: boolean,
  basemap: BasemapId = DEFAULT_BASEMAP
): VectorStyle {
  const isDark = basemap === 'esri_dark';
  const isManual =
    layerKind === 'candidato_pendiente' &&
    feature.properties.origen_datos === 'digitalizacion_manual';
  const color = layerAccentColor(layerKind, basemap, isManual);

  if (layerKind === 'limite_candidato') {
    return {
      color: isSelected ? (isDark ? '#E9E4FF' : '#4C1D95') : color,
      fillColor: isDark ? '#8B7BFF' : '#8B5CF6',
      weight: isSelected ? 3.2 : isDark ? 1.8 : 2.4,
      opacity: 0.9,
      fillOpacity: isSelected ? (isDark ? 0.12 : 0.14) : isDark ? 0.045 : 0.07,
      dashArray: '8 6',
    };
  }

  if (layerKind === 'candidato_pendiente') {
    return {
      color: isSelected ? (isDark ? '#FFE6C7' : '#7C2D12') : color,
      fillColor: isSelected
        ? isDark
          ? '#FF9F45'
          : '#EA580C'
        : isManual
          ? isDark
            ? '#FF7849'
            : '#FB923C'
          : isDark
            ? '#FF9F45'
            : '#F59E0B',
      weight: isSelected ? 3.5 : isDark ? 1.9 : 2.3,
      opacity: 0.95,
      fillOpacity: isSelected
        ? isDark
          ? 0.36
          : 0.5
        : isManual
          ? isDark
            ? 0.22
            : 0.3
          : isDark
            ? 0.14
            : 0.22,
      dashArray: isSelected ? undefined : isManual ? '4 3' : '5 5',
    };
  }

  if (layerKind === 'capa_importada') {
    return {
      color: isSelected ? (isDark ? '#E3FCFF' : '#134E4A') : color,
      fillColor: isDark ? '#22D3EE' : '#06B6D4',
      weight: isSelected ? 3.4 : 2.1,
      opacity: 0.95,
      fillOpacity: isSelected ? (isDark ? 0.34 : 0.45) : isDark ? 0.16 : 0.24,
    };
  }

  if (layerKind === 'via') {
    return {
      color: isSelected ? (isDark ? '#F1EBFF' : '#3B0764') : color,
      fillColor: color,
      weight: isSelected ? 4 : 2.6,
      opacity: 0.95,
      fillOpacity: 0,
      dashArray: feature.properties.categoria === 'peatonal' ? '7 5' : undefined,
    };
  }

  if (layerKind === 'edificio') {
    return {
      color: isSelected ? (isDark ? '#F2F8FF' : '#0F172A') : color,
      fillColor: color,
      weight: isSelected ? 3.4 : 2.2,
      opacity: 0.95,
      fillOpacity: isSelected ? (isDark ? 0.36 : 0.45) : isDark ? 0.18 : 0.3,
    };
  }

  return {
    color: isSelected ? (isDark ? '#F0FFFB' : '#0F172A') : color,
    fillColor: color,
    weight: isSelected ? 3.4 : 2.2,
    opacity: 0.95,
    fillOpacity: isSelected ? (isDark ? 0.38 : 0.48) : isDark ? 0.2 : 0.32,
  };
}

/** Soft canvas halo painted under the polygon layers to give depth without blocking clicks. */
export function haloStyle(
  layerKind: LayerKind,
  basemap: BasemapId = DEFAULT_BASEMAP
): VectorStyle {
  const color = layerAccentColor(layerKind, basemap);
  return {
    color,
    fillColor: color,
    weight: basemap === 'esri_dark' ? 12 : 8,
    opacity: basemap === 'esri_dark' ? 0.08 : 0.12,
    fillOpacity: 0,
  };
}

/** Deterministic content-based key so polygon halos never keep stale geometries when filter counts match. */
export function buildHaloSignature(
  layerKind: LayerKind,
  basemap: BasemapId,
  features: SportsFeature[]
): string {
  return `halo-${layerKind}-${basemap}-${features.map(featureKey).join('|')}`;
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

export type ViewportResolutionInput = {
  sede: string;
  visibleFeatures: SportsFeature[];
  visibleBoundaries: SportsFeature[];
  sedesWithBbox: { codigo: string; bbox: [number, number, number, number] }[];
  hasActiveFilters: boolean;
};

/**
 * Single deterministic viewport resolver.
 * - If a sede is selected, NEVER frames other sedes; if no facilities are visible,
 *   falls back EXCLUSIVELY to that sede's boundary or bbox.
 * - If "Ver todas" (sede === '') is active, frames pertinent visible features or all sedes.
 */
export function computeViewportForState({
  sede,
  visibleFeatures,
  visibleBoundaries,
  sedesWithBbox,
  hasActiveFilters,
}: ViewportResolutionInput): ViewportCommandPayload | null {
  if (sede) {
    if (visibleFeatures.length > 0) {
      return {
        kind: 'filtered',
        features: visibleFeatures,
        boundaries: visibleBoundaries,
      };
    }
    if (visibleBoundaries.length > 0) {
      return {
        kind: 'filtered',
        features: [],
        boundaries: visibleBoundaries,
      };
    }
    const matched = sedesWithBbox.find((s) => s.codigo === sede);
    if (matched) {
      return { kind: 'sede', bbox: matched.bbox };
    }
    return null;
  }

  if (visibleFeatures.length > 0) {
    return {
      kind: 'filtered',
      features: visibleFeatures,
      boundaries: visibleBoundaries,
    };
  }
  if (!hasActiveFilters && sedesWithBbox.length > 0) {
    return {
      kind: 'all_sedes',
      bboxes: sedesWithBbox.map((s) => s.bbox),
    };
  }
  if (sedesWithBbox.length > 0) {
    return {
      kind: 'all_sedes',
      bboxes: sedesWithBbox.map((s) => s.bbox),
    };
  }
  if (visibleBoundaries.length > 0) {
    return {
      kind: 'filtered',
      features: [],
      boundaries: visibleBoundaries,
    };
  }
  return null;
}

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

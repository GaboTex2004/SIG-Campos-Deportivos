import type { LayerKind, LegendItem, SportsFeature } from '../sports/sports.types';
import { featureKey } from '../../shared/utils/filter';

export const DEFAULT_TILE_URL =
  'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

export const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

export type TileConfig = {
  url: string;
  attribution: string;
  maxZoom: number;
};

export function resolveTileConfig(env?: {
  VITE_TILE_URL?: string;
  VITE_TILE_ATTRIBUTION?: string;
}): TileConfig {
  const customUrl = env?.VITE_TILE_URL?.trim();
  const customAttr = env?.VITE_TILE_ATTRIBUTION?.trim();
  return {
    url: customUrl || DEFAULT_TILE_URL,
    attribution: customAttr || OSM_ATTRIBUTION,
    maxZoom: 19,
  };
}

export const DEFAULT_COLORS: Record<LayerKind, string> = {
  area: '#1A7F37',
  edificio: '#1D4ED8',
  punto_interes: '#24292F',
  via: '#A0522D',
  candidato_pendiente: '#D97706',
  limite_candidato: '#6D28D9',
  capa_importada: '#0D9488',
};

export const DEFAULT_LEGEND: LegendItem[] = [
  {
    capa: 'area',
    categoria: 'Campos deportivos',
    color: '#1A7F37',
    tipos: [{ codigo: 'DEPORTIVO', nombre: 'Canchas abiertas y piscinas' }],
  },
  {
    capa: 'edificio',
    categoria: 'Edificios deportivos',
    color: '#1D4ED8',
    tipos: [{ codigo: 'EDIFICIO_DEPORTIVO', nombre: 'Coliseos y gimnasios' }],
  },
  {
    capa: 'punto_interes',
    categoria: 'Accesos y servicios',
    color: '#24292F',
    tipos: [{ codigo: 'ENTRADA', nombre: 'Entradas y puntos de interés' }],
  },
  {
    capa: 'via',
    categoria: 'Senderos y vías',
    color: '#A0522D',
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
  const color = feature.properties.color || DEFAULT_COLORS[layerKind];
  if (layerKind === 'limite_candidato') {
    return {
      color: isSelected ? '#4C1D95' : color,
      fillColor: '#8B5CF6',
      weight: isSelected ? 3.5 : 2.5,
      opacity: 0.9,
      fillOpacity: isSelected ? 0.14 : 0.07,
      dashArray: '8 6',
    };
  }
  if (layerKind === 'candidato_pendiente') {
    const isManual =
      feature.properties.origen_datos === 'digitalizacion_manual';
    const baseColor = isManual ? '#C2410C' : color;
    return {
      color: isSelected ? '#7C2D12' : baseColor,
      fillColor: isSelected ? '#EA580C' : isManual ? '#FB923C' : '#F59E0B',
      weight: isSelected ? 4 : 2.3,
      opacity: 0.95,
      fillOpacity: isSelected ? 0.52 : isManual ? 0.3 : 0.22,
      dashArray: isSelected ? undefined : isManual ? '4 3' : '6 4',
    };
  }
  if (layerKind === 'capa_importada') {
    return {
      color: isSelected ? '#134E4A' : color,
      fillColor: isSelected ? '#0F766E' : '#14B8A6',
      weight: isSelected ? 3.5 : 2.2,
      opacity: 0.95,
      fillOpacity: isSelected ? 0.48 : 0.24,
    };
  }
  if (layerKind === 'via') {
    return {
      color,
      fillColor: color,
      weight: isSelected ? 3.5 : 2.5,
      opacity: 0.9,
      fillOpacity: isSelected ? 0.35 : 0.18,
      dashArray: feature.properties.categoria === 'peatonal' ? '6 4' : undefined,
    };
  }
  if (layerKind === 'edificio') {
    return {
      color: isSelected ? '#0F172A' : color,
      fillColor: color,
      weight: isSelected ? 3.5 : 2.5,
      fillOpacity: isSelected ? 0.45 : 0.3,
    };
  }
  return {
    color: isSelected ? '#0F172A' : color,
    fillColor: color,
    weight: isSelected ? 3.5 : 2.5,
    fillOpacity: isSelected ? 0.48 : 0.32,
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

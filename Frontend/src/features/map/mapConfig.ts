import type { LayerKind, LegendItem, SportsFeature } from '../sports/sports.types';

export const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

export const DEFAULT_COLORS: Record<LayerKind, string> = {
  area: '#1A7F37',
  edificio: '#1D4ED8',
  punto_interes: '#24292F',
  via: '#A0522D',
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
    'El esquema común está pendiente de instalación en Supabase. Las capas oficiales aún no están disponibles.',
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
  if (layerKind === 'via') {
    return {
      color,
      weight: isSelected ? 5 : 3,
      opacity: 0.9,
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
    weight: isSelected ? 3.5 : 2,
    fillOpacity: isSelected ? 0.45 : 0.28,
  };
}

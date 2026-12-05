import { get } from '../../shared/api/client';
import type {
  ArcGisPackageInfo,
  LegendItem,
  MapLayersBundle,
  SedeItem,
  SportsCollection,
  SportsFeature,
} from './sports.types';

export const fetchAreas = (signal?: AbortSignal) =>
  get<SportsCollection>('/api/areas', signal);

export const fetchAreaByCode = (codigo: string, signal?: AbortSignal) =>
  get<SportsFeature>(`/api/areas/${encodeURIComponent(codigo)}`, signal);

export const fetchEdificios = (signal?: AbortSignal) =>
  get<SportsCollection>('/api/edificios', signal);

export const fetchPuntosInteres = (signal?: AbortSignal) =>
  get<SportsCollection>('/api/puntos-interes', signal);

export const fetchVias = (signal?: AbortSignal) =>
  get<SportsCollection>('/api/vias', signal);

export const fetchSedes = (signal?: AbortSignal) =>
  get<{ items: SedeItem[] }>('/api/sedes', signal);

export const fetchLeyenda = (signal?: AbortSignal) =>
  get<{ items: LegendItem[] }>('/api/leyenda', signal);

export const fetchMapBundle = (signal?: AbortSignal) =>
  get<MapLayersBundle>('/api/mapa/geojson', signal);

export const fetchArcGisPackageInfo = (signal?: AbortSignal) =>
  get<ArcGisPackageInfo>('/api/cartografia/paquete-arcgis/info', signal);

// Backward-compatible alias
export const fetchSports = fetchAreas;

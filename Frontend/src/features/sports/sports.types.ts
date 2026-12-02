import type { Feature, FeatureCollection, Geometry } from 'geojson';

export type LayerKind =
  | 'area'
  | 'edificio'
  | 'punto_interes'
  | 'via'
  | 'candidato_pendiente'
  | 'limite_candidato';

export type SportsProperties = {
  layer?: LayerKind;
  estado_verificacion?: 'confirmado' | 'pendiente' | 'candidato_no_oficial';
  codigo: string;
  osm_id?: string;
  nombre?: string;
  alias?: string[];
  sede?: string;
  sede_nombre?: string;
  tipo?: string;
  tipo_nombre?: string;
  categoria?: string;
  color?: string;
  icono?: string;
  material?: string;
  superficie?: string;
  capacidad?: number;
  acceso?: string;
  uso?: string;
  pisos?: number;
  ascensor?: boolean;
  piso?: number;
  accesible?: boolean;
  techado?: boolean;
  nota?: string;
  descripcion?: string;
  area_m2?: number;
  longitud_m?: number;
  verificado_en?: string;
  evidencia?: string;
  procedencia?: string;
  leisure?: string;
  sport?: string;
  operator?: string;
  source?: string;
  spatial_rel?: string;
  distance_m?: number;
  boundary_ref?: string;
  bbox?: [number, number, number, number];
  grupo_id?: number;
  fotos?: string[];
};

export type SportsFeature = Feature<Geometry, SportsProperties>;
export type SportsCollection = FeatureCollection<Geometry, SportsProperties> & {
  crs?: string;
  layer?: LayerKind;
};

export type SedeItem = {
  codigo: string;
  nombre: string;
  tipo?: string;
  municipio?: string;
  direccion?: string;
  area_m2?: number | null;
  osm_id?: string;
  estado?: string;
  bbox?: [number, number, number, number] | null;
};

export type LegendItem = {
  capa: LayerKind;
  categoria: string;
  color: string;
  icono?: string | null;
  tipos: { codigo: string; nombre: string }[];
};

export type MapLayersBundle = {
  crs: string;
  mode?: 'postgis' | 'local_geojson';
  data_source?: 'postgis' | 'geojson';
  warning?: string;
  counts?: {
    confirmed: number;
    pending_candidates: number;
    discarded_excluded: number;
    boundaries: number;
  };
  layers: {
    areas: SportsCollection;
    edificios: SportsCollection;
    puntos_interes: SportsCollection;
    vias: SportsCollection;
    candidatos_pendientes?: SportsCollection;
    limites_candidatos?: SportsCollection;
  };
  sedes: SedeItem[];
  leyenda: LegendItem[];
};

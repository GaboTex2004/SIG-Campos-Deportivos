import type { Feature, FeatureCollection, Geometry } from 'geojson';

export type LayerKind =
  | 'area'
  | 'edificio'
  | 'punto_interes'
  | 'via'
  | 'candidato_pendiente'
  | 'limite_candidato'
  | 'capa_importada';

export type VerificationStatus =
  | 'confirmado'
  | 'pendiente'
  | 'candidato_no_oficial'
  | 'temporal_importada';

export type SportsProperties = {
  layer?: LayerKind;
  estado_verificacion?: VerificationStatus;
  es_nombre_oficial?: boolean;
  codigo: string;
  osm_id?: string;
  osm_url?: string | null;
  geom_type?: string;
  nombre?: string;
  nombre_registrado?: string | null;
  alias?: string[];
  sede?: string | null;
  sede_nombre?: string | null;
  categoria?: string | null;
  categoria_nombre?: string | null;
  tipo?: string | null;
  tipo_nombre?: string | null;
  sports?: string[];
  sports_es?: string[];
  color?: string;
  icono?: string;
  material?: string | null;
  superficie?: string | null;
  capacidad?: number | null;
  acceso?: string | null;
  uso?: string | null;
  pisos?: number | null;
  ascensor?: boolean | null;
  piso?: number | null;
  accesible?: boolean | null;
  techado?: boolean | null;
  nota?: string | null;
  descripcion?: string | null;
  area_m2?: number | null;
  area_m2_preliminar?: number | null;
  area_metodo?: string | null;
  longitud_m?: number | null;
  perimetro_m?: number | null;
  verificado_en?: string | null;
  evidencia?: string | null;
  procedencia?: string | null;
  leisure?: string | null;
  sport?: string | null;
  building?: string | null;
  operator?: string | null;
  source?: string | null;
  source_file?: string | null;
  spatial_rel?: string | null;
  distance_m?: number | null;
  boundary_ref?: string | null;
  bbox?: [number, number, number, number] | null;
  grupo_id?: number | null;
  fotos?: string[];
  imported_layer_name?: string;
  imported_attributes?: Record<string, unknown>;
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

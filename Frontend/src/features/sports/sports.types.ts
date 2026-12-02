import type { Feature, FeatureCollection, Geometry } from 'geojson';

export type LayerKind = 'area' | 'edificio' | 'punto_interes' | 'via';

export type SportsProperties = {
  layer?: LayerKind;
  codigo: string;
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
  layers: {
    areas: SportsCollection;
    edificios: SportsCollection;
    puntos_interes: SportsCollection;
    vias: SportsCollection;
  };
  sedes: SedeItem[];
  leyenda: LegendItem[];
};

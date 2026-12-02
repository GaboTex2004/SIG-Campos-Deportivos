import type {Feature, Geometry, FeatureCollection} from 'geojson';
export type SportsProperties = {codigo:string; nombre?:string; sede?:string; tipo?:string; material?:string; acceso?:string; area_m2?:number; verificado_en?:string; fotos?:string[]};
export type SportsFeature = Feature<Geometry, SportsProperties>;
export type SportsCollection = FeatureCollection<Geometry, SportsProperties>;
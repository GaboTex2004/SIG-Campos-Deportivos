declare module 'shpjs' {
  import type { FeatureCollection, GeoJsonProperties, Geometry } from 'geojson';

  export type ShpGeoJson = FeatureCollection<Geometry, GeoJsonProperties> & {
    fileName?: string;
  };

  export type ShpInputObject = {
    shp: ArrayBuffer | ArrayBufferView | DataView;
    dbf?: ArrayBuffer | ArrayBufferView | DataView;
    prj?: string | ArrayBuffer | ArrayBufferView | DataView;
    cpg?: string | ArrayBuffer | ArrayBufferView | DataView;
  };

  export function parseZip(
    buffer: ArrayBuffer | ArrayBufferView | DataView,
    whiteList?: string[]
  ): Promise<ShpGeoJson | ShpGeoJson[]>;

  export function getShapefile(
    input: string | ArrayBuffer | ArrayBufferView | DataView | ShpInputObject,
    whiteList?: string[]
  ): Promise<ShpGeoJson | ShpGeoJson[]>;

  export default getShapefile;
}

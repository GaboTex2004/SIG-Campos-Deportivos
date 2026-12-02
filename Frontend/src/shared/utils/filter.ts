import type {SportsFeature} from '../../features/sports/sports.types';
export function filterSports(features:SportsFeature[],q:string,sede:string,tipo:string){
 const norm=(s:string)=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase();
 return features.filter(f=>norm(f.properties.nombre||'').includes(norm(q))&&(!sede||f.properties.sede===sede)&&(!tipo||f.properties.tipo===tipo));
}
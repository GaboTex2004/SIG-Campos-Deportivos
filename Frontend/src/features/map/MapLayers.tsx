import {GeoJSON} from 'react-leaflet'; import L from 'leaflet'; import type {SportsFeature} from '../sports/sports.types';
export default function MapLayers({features,onSelect}:{features:SportsFeature[];onSelect:(f:SportsFeature)=>void}){
 return <>{features.map(f=><GeoJSON key={f.properties.codigo+JSON.stringify(f.geometry)} data={f} style={{color:'#1A7F37',weight:2,fillOpacity:.25}}
 pointToLayer={(_,latlng)=>L.circleMarker(latlng,{radius:7,color:'#1A7F37'})}
 onEachFeature={(_,layer)=>{const text=document.createElement('span');text.textContent=f.properties.nombre||'No registrado';layer.bindPopup(text);layer.on('click',()=>onSelect(f));}}/>)}</>;
}
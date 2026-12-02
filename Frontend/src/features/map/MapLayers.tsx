import { GeoJSON } from 'react-leaflet';
import L from 'leaflet';
import { DEFAULT_COLORS, styleForFeature } from './mapConfig';
import type { LayerKind, SportsFeature } from '../sports/sports.types';

type MapLayersProps = {
  features: SportsFeature[];
  layerKind: LayerKind;
  selectedCode?: string | null;
  onSelect: (feature: SportsFeature) => void;
};

export default function MapLayers({
  features,
  layerKind,
  selectedCode,
  onSelect,
}: MapLayersProps) {
  return (
    <>
      {features.map((f) => {
        const isSelected = selectedCode === f.properties.codigo;
        const color = f.properties.color || DEFAULT_COLORS[layerKind];
        return (
          <GeoJSON
            key={`${layerKind}-${f.properties.codigo}-${isSelected ? 'sel' : 'base'}-${JSON.stringify(f.geometry)}`}
            data={f}
            style={() => styleForFeature(f, layerKind, isSelected)}
            pointToLayer={(_, latlng) =>
              L.circleMarker(latlng, {
                radius: isSelected ? 9 : 7,
                color: isSelected ? '#0F172A' : color,
                fillColor: color,
                fillOpacity: 0.85,
                weight: isSelected ? 3 : 2,
              })
            }
            onEachFeature={(_, layer) => {
              const container = document.createElement('div');
              const title = document.createElement('strong');
              title.textContent = f.properties.nombre || f.properties.codigo;
              const sub = document.createElement('div');
              sub.textContent = [f.properties.codigo, f.properties.tipo_nombre || f.properties.tipo]
                .filter(Boolean)
                .join(' · ');
              container.appendChild(title);
              container.appendChild(sub);
              layer.bindPopup(container);
              layer.on('click', () => onSelect(f));
            }}
          />
        );
      })}
    </>
  );
}

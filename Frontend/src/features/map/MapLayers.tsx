import { GeoJSON } from 'react-leaflet';
import L from 'leaflet';
import { DEFAULT_COLORS, styleForFeature } from './mapConfig';
import { featureKey } from '../../shared/utils/filter';
import type { LayerKind, SportsFeature } from '../sports/sports.types';

type MapLayersProps = {
  features: SportsFeature[];
  layerKind: LayerKind;
  selectedKey?: string | null;
  onSelect: (feature: SportsFeature) => void;
};

export default function MapLayers({
  features,
  layerKind,
  selectedKey,
  onSelect,
}: MapLayersProps) {
  return (
    <>
      {features.map((f) => {
        const key = featureKey(f);
        const isSelected = selectedKey === key;
        const color = f.properties.color || DEFAULT_COLORS[layerKind];
        return (
          <GeoJSON
            key={`${key}-${isSelected ? 'sel' : 'base'}`}
            data={f}
            style={() => styleForFeature(f, layerKind, isSelected)}
            pointToLayer={(_, latlng) =>
              L.circleMarker(latlng, {
                radius: isSelected ? 10 : layerKind === 'candidato_pendiente' ? 8 : 7,
                color: isSelected ? '#0F172A' : color,
                fillColor: layerKind === 'candidato_pendiente' ? '#F59E0B' : color,
                fillOpacity: 0.88,
                weight: isSelected ? 3 : 2,
                dashArray:
                  layerKind === 'candidato_pendiente' && !isSelected
                    ? '3 2'
                    : undefined,
              })
            }
            onEachFeature={(_, layer) => {
              const container = document.createElement('div');
              const title = document.createElement('strong');
              title.textContent = f.properties.nombre || f.properties.codigo;
              const sub = document.createElement('div');
              const parts = [
                f.properties.osm_id || f.properties.codigo,
                f.properties.categoria_nombre || f.properties.tipo_nombre || f.properties.tipo,
                layerKind === 'candidato_pendiente'
                  ? 'PENDIENTE (candidato OSM)'
                  : layerKind === 'limite_candidato'
                    ? 'LÍMITE CANDIDATO (OSM)'
                    : null,
              ].filter(Boolean);
              sub.textContent = parts.join(' · ');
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

import { GeoJSON } from 'react-leaflet';
import L from 'leaflet';
import { DEFAULT_COLORS, styleForFeature } from './mapConfig';
import { featureKey } from '../../shared/utils/filter';
import type { LayerKind, SportsFeature } from '../sports/sports.types';

type MapLayersProps = {
  features: SportsFeature[];
  layerKind: LayerKind;
  selectedKey?: string | null;
  showLabels?: boolean;
  onSelect: (feature: SportsFeature) => void;
};

export default function MapLayers({
  features,
  layerKind,
  selectedKey,
  showLabels = false,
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
            key={`${key}-${isSelected ? 'sel' : 'base'}-${showLabels ? 'lbl' : 'nolbl'}`}
            data={f}
            style={() => styleForFeature(f, layerKind, isSelected)}
            pointToLayer={(_, latlng) =>
              L.circleMarker(latlng, {
                radius: isSelected ? 10 : layerKind === 'candidato_pendiente' ? 8 : 7,
                color: isSelected ? '#0F172A' : color,
                fillColor:
                  layerKind === 'candidato_pendiente'
                    ? '#F59E0B'
                    : layerKind === 'capa_importada'
                      ? '#14B8A6'
                      : color,
                fillOpacity: 0.88,
                weight: isSelected ? 3 : 2,
                dashArray:
                  layerKind === 'candidato_pendiente' && !isSelected
                    ? '3 2'
                    : undefined,
              })
            }
            onEachFeature={(_, layer) => {
              const labelText = f.properties.nombre || f.properties.codigo;
              const container = document.createElement('div');
              const title = document.createElement('strong');
              title.textContent = labelText;
              const sub = document.createElement('div');
              const originBadge =
                f.properties.origen_datos === 'digitalizacion_manual'
                  ? 'PENDIENTE (digitalización manual)'
                  : f.properties.origen_datos === 'levantamiento_campo'
                    ? 'PENDIENTE (levantamiento de campo)'
                    : 'PENDIENTE (candidato OSM)';
              const displayCode = f.properties.codigo || f.properties.osm_id;
              const parts = [
                displayCode,
                layerKind === 'capa_importada'
                  ? f.properties.imported_layer_name || 'Capa importada (solo navegador)'
                  : f.properties.tipo_nombre ||
                    f.properties.categoria_nombre ||
                    f.properties.tipo,
                layerKind === 'candidato_pendiente'
                  ? originBadge
                  : layerKind === 'limite_candidato'
                    ? 'LÍMITE CANDIDATO (OSM)'
                    : layerKind === 'capa_importada'
                      ? 'SOLO NAVEGADOR (NO BD)'
                      : null,
              ].filter(Boolean);
              sub.textContent = parts.join(' · ');
              container.appendChild(title);
              container.appendChild(sub);
              layer.bindPopup(container);
              if (showLabels && labelText) {
                layer.bindTooltip(labelText, {
                  permanent: true,
                  direction: 'center',
                  className: 'map-label-tooltip',
                });
              }
              layer.on('click', () => onSelect(f));
            }}
          />
        );
      })}
    </>
  );
}

import { GeoJSON } from 'react-leaflet';
import L from 'leaflet';
import type { FeatureCollection, Geometry } from 'geojson';
import {
  DEFAULT_COLORS,
  haloStyle,
  styleForFeature,
} from './mapConfig';
import { featureKey } from '../../shared/utils/filter';
import type {
  LayerKind,
  SportsFeature,
  SportsProperties,
} from '../sports/sports.types';

type MapLayersProps = {
  features: SportsFeature[];
  layerKind: LayerKind;
  selectedKey?: string | null;
  showLabels?: boolean;
  onSelect: (feature: SportsFeature) => void;
};

const HALO_LAYERS: LayerKind[] = ['area', 'edificio', 'capa_importada'];
const HALO_LIMIT = 180;

function pointIcon(layerKind: LayerKind, isSelected: boolean) {
  const color = DEFAULT_COLORS[layerKind];
  const classes = [
    'point-marker',
    `point-marker--${layerKind}`,
    isSelected ? 'is-selected' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return L.divIcon({
    className: 'point-marker-wrap',
    html: `<span class="${classes}" style="--dot:${color}"><span class="point-marker__dot"></span></span>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
    popupAnchor: [0, -12],
  });
}

export default function MapLayers({
  features,
  layerKind,
  selectedKey,
  showLabels = false,
  onSelect,
}: MapLayersProps) {
  if (features.length === 0) return null;

  const collection: FeatureCollection<Geometry, SportsProperties> = {
    type: 'FeatureCollection',
    features,
  };
  const withHalo =
    HALO_LAYERS.includes(layerKind) && features.length <= HALO_LIMIT;
  const color = DEFAULT_COLORS[layerKind];

  return (
    <>
      {withHalo && (
        <GeoJSON
          key={`halo-${layerKind}-${features.length}`}
          data={collection}
          style={() => haloStyle(layerKind)}
          interactive={false}
        />
      )}

      {features.map((f) => {
        const key = featureKey(f);
        const isSelected = selectedKey === key;
        return (
          <GeoJSON
            key={`${key}-${isSelected ? 'sel' : 'base'}-${showLabels ? 'lbl' : 'nolbl'}`}
            data={f}
            style={() => styleForFeature(f, layerKind, isSelected)}
            pointToLayer={(_, latlng) =>
              L.marker(latlng, {
                icon: pointIcon(layerKind, isSelected),
                keyboard: true,
                riseOnHover: true,
                title: f.properties.nombre || f.properties.codigo,
              })
            }
            onEachFeature={(_, layer) => {
              const labelText = f.properties.nombre || f.properties.codigo;
              const container = document.createElement('div');
              const title = document.createElement('strong');
              title.textContent = labelText;
              const sub = document.createElement('div');
              sub.className = 'popup-sub';
              const parts = [
                f.properties.osm_id || f.properties.codigo,
                layerKind === 'capa_importada'
                  ? f.properties.imported_layer_name || 'Capa importada (solo navegador)'
                  : f.properties.categoria_nombre ||
                    f.properties.tipo_nombre ||
                    f.properties.tipo,
                layerKind === 'candidato_pendiente'
                  ? 'Pendiente · candidato OSM'
                  : layerKind === 'limite_candidato'
                    ? 'Límite candidato OSM'
                    : layerKind === 'capa_importada'
                      ? 'Solo navegador · no guardado en BD'
                      : null,
              ].filter(Boolean);
              sub.textContent = parts.join(' · ');
              container.appendChild(title);
              container.appendChild(sub);
              layer.bindPopup(container, {
                closeButton: true,
                autoPanPadding: L.point(24, 24),
                className: 'sig-popup',
              });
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

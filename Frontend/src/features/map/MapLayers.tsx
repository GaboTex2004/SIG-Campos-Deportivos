import { GeoJSON } from 'react-leaflet';
import L from 'leaflet';
import type { FeatureCollection, Geometry } from 'geojson';
import {
  DEFAULT_BASEMAP,
  buildHaloSignature,
  haloStyle,
  layerAccentColor,
  styleForFeature,
  type BasemapId,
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
  basemap?: BasemapId;
  selectedKey?: string | null;
  showLabels?: boolean;
  onSelect: (feature: SportsFeature) => void;
};

const HALO_LAYERS: LayerKind[] = ['area', 'edificio', 'capa_importada'];
const HALO_LIMIT = 180;

function pointIcon(
  feature: SportsFeature,
  layerKind: LayerKind,
  basemap: BasemapId,
  isSelected: boolean
) {
  const isManual =
    layerKind === 'candidato_pendiente' &&
    feature.properties.origen_datos === 'digitalizacion_manual';
  const color = layerAccentColor(layerKind, basemap, isManual);
  const classes = [
    'point-marker',
    `point-marker--${layerKind}`,
    isManual ? 'point-marker--manual' : '',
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
  basemap = DEFAULT_BASEMAP,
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
  // Deterministic content-based key prevents stale halo geometries when filter sets have equal lengths
  const haloKey = withHalo
    ? buildHaloSignature(layerKind, basemap, features)
    : '';

  return (
    <>
      {withHalo && (
        <GeoJSON
          key={haloKey}
          data={collection}
          style={() => haloStyle(layerKind, basemap)}
          interactive={false}
        />
      )}

      {features.map((f) => {
        const key = featureKey(f);
        const isSelected = selectedKey === key;
        return (
          <GeoJSON
            key={`${key}-${basemap}-${isSelected ? 'sel' : 'base'}-${showLabels ? 'lbl' : 'nolbl'}`}
            data={f}
            style={() => styleForFeature(f, layerKind, isSelected, basemap)}
            pointToLayer={(_, latlng) =>
              L.marker(latlng, {
                icon: pointIcon(f, layerKind, basemap, isSelected),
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

              const originBadge =
                f.properties.origen_datos === 'digitalizacion_manual'
                  ? 'Pendiente · digitalización manual'
                  : f.properties.origen_datos === 'levantamiento_campo'
                    ? 'Pendiente · levantamiento de campo'
                    : 'Pendiente · candidato OSM';

              const displayCode = f.properties.codigo || f.properties.osm_id;
              const secondaryOsm =
                f.properties.osm_id && f.properties.osm_id !== displayCode
                  ? `OSM ${f.properties.osm_id}`
                  : null;

              const parts = [
                displayCode,
                secondaryOsm,
                layerKind === 'capa_importada'
                  ? f.properties.imported_layer_name ||
                    'Capa importada (solo navegador)'
                  : f.properties.tipo_nombre ||
                    f.properties.categoria_nombre ||
                    f.properties.tipo,
                layerKind === 'candidato_pendiente'
                  ? originBadge
                  : layerKind === 'limite_candidato'
                    ? 'Límite referencial OSM (no oficial)'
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

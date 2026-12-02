// Map container pattern adapted from fastapi-with-postgis (MIT).
import { useEffect } from 'react';
import { LayersControl, LayerGroup, MapContainer, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import MapLayers from './MapLayers';
import { OSM_ATTRIBUTION } from './mapConfig';
import type { LayerKind, SportsFeature } from '../sports/sports.types';

function FitBounds({
  features,
  selected,
}: {
  features: SportsFeature[];
  selected: SportsFeature | null;
}) {
  const map = useMap();
  useEffect(() => {
    if (selected) {
      if (selected.geometry.type === 'Point') {
        const [lon, lat] = selected.geometry.coordinates;
        map.setView([lat, lon], 18);
        return;
      }
      const bounds = L.geoJSON(selected).getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [45, 45], maxZoom: 18 });
      }
      return;
    }
    if (features.length > 0) {
      const bounds = L.geoJSON(features).getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [35, 35], maxZoom: 18 });
      }
    }
  }, [features, selected, map]);
  return null;
}

type MapViewProps = {
  layers: Record<LayerKind, SportsFeature[]>;
  allFeatures: SportsFeature[];
  selected: SportsFeature | null;
  onSelect: (feature: SportsFeature) => void;
};

export default function MapView({
  layers,
  allFeatures,
  selected,
  onSelect,
}: MapViewProps) {
  const selectedCode = selected?.properties.codigo ?? null;
  return (
    <MapContainer center={[-17.775, -63.19]} zoom={14} className="map" preferCanvas>
      <TileLayer
        attribution={OSM_ATTRIBUTION}
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <LayersControl position="topright">
        <LayersControl.Overlay checked name="Campos deportivos">
          <LayerGroup>
            <MapLayers
              features={layers.area}
              layerKind="area"
              selectedCode={selectedCode}
              onSelect={onSelect}
            />
          </LayerGroup>
        </LayersControl.Overlay>
        <LayersControl.Overlay checked name="Edificios deportivos">
          <LayerGroup>
            <MapLayers
              features={layers.edificio}
              layerKind="edificio"
              selectedCode={selectedCode}
              onSelect={onSelect}
            />
          </LayerGroup>
        </LayersControl.Overlay>
        <LayersControl.Overlay checked name="Accesos y puntos de interés">
          <LayerGroup>
            <MapLayers
              features={layers.punto_interes}
              layerKind="punto_interes"
              selectedCode={selectedCode}
              onSelect={onSelect}
            />
          </LayerGroup>
        </LayersControl.Overlay>
        <LayersControl.Overlay checked name="Senderos y vías">
          <LayerGroup>
            <MapLayers
              features={layers.via}
              layerKind="via"
              selectedCode={selectedCode}
              onSelect={onSelect}
            />
          </LayerGroup>
        </LayersControl.Overlay>
      </LayersControl>
      <FitBounds features={allFeatures} selected={selected} />
    </MapContainer>
  );
}

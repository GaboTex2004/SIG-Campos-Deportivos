// Map container pattern adapted from fastapi-with-postgis (MIT).
import { useEffect, useState } from 'react';
import {
  LayersControl,
  LayerGroup,
  MapContainer,
  TileLayer,
  useMap,
} from 'react-leaflet';
import L from 'leaflet';
import MapLayers from './MapLayers';
import { resolveTileConfig } from './mapConfig';
import type { LayerKind, SportsFeature } from '../sports/sports.types';

function FitController({
  features,
  boundaries,
  selected,
  focusBbox,
  focusTick,
}: {
  features: SportsFeature[];
  boundaries: SportsFeature[];
  selected: SportsFeature | null;
  focusBbox: [number, number, number, number] | null;
  focusTick: number;
}) {
  const map = useMap();

  useEffect(() => {
    if (!focusBbox) return;
    const [west, south, east, north] = focusBbox;
    map.fitBounds(
      [
        [south, west],
        [north, east],
      ],
      { padding: [30, 30], maxZoom: 17 }
    );
  }, [focusBbox, focusTick, map]);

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
    const target = features.length > 0 ? features : boundaries;
    if (target.length > 0) {
      const bounds = L.geoJSON(target).getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [35, 35], maxZoom: 17 });
      }
    }
  }, [features, boundaries, selected, map]);

  return null;
}

type MapViewProps = {
  layers: Record<LayerKind, SportsFeature[]>;
  boundaries: SportsFeature[];
  confirmedFeatures: SportsFeature[];
  isLocalMode: boolean;
  selected: SportsFeature | null;
  focusBbox: [number, number, number, number] | null;
  focusTick: number;
  onSelect: (feature: SportsFeature) => void;
};

export default function MapView({
  layers,
  boundaries,
  confirmedFeatures,
  isLocalMode,
  selected,
  focusBbox,
  focusTick,
  onSelect,
}: MapViewProps) {
  const [tileError, setTileError] = useState(false);
  const selectedCode = selected?.properties.codigo ?? null;
  const tile = resolveTileConfig(
    (import.meta as unknown as { env?: Record<string, string | undefined> }).env
  );

  return (
    <div className="map-shell">
      {tileError && (
        <div role="alert" className="tile-warning">
          No se pudieron cargar algunas teselas del mapa base. Las capas
          vectoriales siguen disponibles.
        </div>
      )}
      <MapContainer
        center={[-17.775, -63.19]}
        zoom={14}
        className="map"
        preferCanvas
      >
        <TileLayer
          attribution={tile.attribution}
          url={tile.url}
          maxZoom={tile.maxZoom}
          eventHandlers={{
            tileerror: () => setTileError(true),
            tileload: () => setTileError(false),
          }}
        />
        <LayersControl position="topright">
          <LayersControl.Overlay checked name="Campos deportivos confirmados">
            <LayerGroup>
              <MapLayers
                features={layers.area}
                layerKind="area"
                selectedCode={selectedCode}
                onSelect={onSelect}
              />
            </LayerGroup>
          </LayersControl.Overlay>
          <LayersControl.Overlay checked name="Edificios deportivos confirmados">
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
          {isLocalMode && (
            <LayersControl.Overlay
              checked
              name="Límites universitarios candidatos (OSM)"
            >
              <LayerGroup>
                <MapLayers
                  features={boundaries}
                  layerKind="limite_candidato"
                  selectedCode={selectedCode}
                  onSelect={onSelect}
                />
              </LayerGroup>
            </LayersControl.Overlay>
          )}
          {isLocalMode && (
            <LayersControl.Overlay
              checked={false}
              name="Candidatos deportivos pendientes (sin verificar)"
            >
              <LayerGroup>
                <MapLayers
                  features={layers.candidato_pendiente}
                  layerKind="candidato_pendiente"
                  selectedCode={selectedCode}
                  onSelect={onSelect}
                />
              </LayerGroup>
            </LayersControl.Overlay>
          )}
        </LayersControl>
        {isLocalMode && selected?.properties.layer === 'candidato_pendiente' && (
          <MapLayers
            features={[selected]}
            layerKind="candidato_pendiente"
            selectedCode={selectedCode}
            onSelect={onSelect}
          />
        )}
        <FitController
          features={confirmedFeatures}
          boundaries={boundaries}
          selected={selected}
          focusBbox={focusBbox}
          focusTick={focusTick}
        />
      </MapContainer>
    </div>
  );
}

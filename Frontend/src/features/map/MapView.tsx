// Map container pattern adapted from fastapi-with-postgis (MIT).
import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import MapLayers from './MapLayers';
import MapControls, {
  type BaseLayerKey,
  type LayerVisibility,
} from './MapControls';
import {
  resolveTileConfig,
  selectRenderedPending,
  UAGRM_CENTER,
  type ViewportCommand,
} from './mapConfig';
import { featureKey } from '../../shared/utils/filter';
import type { LayerKind, SportsFeature } from '../sports/sports.types';

function ViewportController({ command }: { command: ViewportCommand | null }) {
  const map = useMap();

  useEffect(() => {
    if (!command) return;

    if (command.kind === 'selected') {
      const f = command.feature;
      if (f.geometry.type === 'Point') {
        const [lon, lat] = f.geometry.coordinates;
        map.setView([lat, lon], 18);
        return;
      }
      const bounds = L.geoJSON(f).getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [45, 45], maxZoom: 18 });
      }
      return;
    }

    if (command.kind === 'sede') {
      const [west, south, east, north] = command.bbox;
      map.fitBounds(
        [
          [south, west],
          [north, east],
        ],
        { padding: [30, 30], maxZoom: 17 }
      );
      return;
    }

    if (command.kind === 'all_sedes') {
      if (command.bboxes.length === 0) return;
      const west = Math.min(...command.bboxes.map((b) => b[0]));
      const south = Math.min(...command.bboxes.map((b) => b[1]));
      const east = Math.max(...command.bboxes.map((b) => b[2]));
      const north = Math.max(...command.bboxes.map((b) => b[3]));
      map.fitBounds(
        [
          [south, west],
          [north, east],
        ],
        { padding: [30, 30], maxZoom: 16 }
      );
      return;
    }

    if (command.kind === 'filtered') {
      const target =
        command.features.length > 0 ? command.features : command.boundaries;
      if (target.length > 0) {
        const bounds = L.geoJSON(target).getBounds();
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [35, 35], maxZoom: 17 });
        }
      }
    }
  }, [command, map]);

  return null;
}

type MapViewProps = {
  layers: Record<LayerKind, SportsFeature[]>;
  boundaries: SportsFeature[];
  importedFeatures?: SportsFeature[];
  isLocalMode: boolean;
  showPendingLayer: boolean;
  showBoundariesLayer: boolean;
  showImportedLayer?: boolean;
  showImportedLabels?: boolean;
  selected: SportsFeature | null;
  viewportCommand: ViewportCommand | null;
  onSelect: (feature: SportsFeature) => void;
};

export default function MapView({
  layers,
  boundaries,
  importedFeatures = [],
  isLocalMode,
  showPendingLayer,
  showBoundariesLayer,
  showImportedLayer = true,
  showImportedLabels = false,
  selected,
  viewportCommand,
  onSelect,
}: MapViewProps) {
  const [tileError, setTileError] = useState(false);
  const [visibility, setVisibility] = useState<LayerVisibility>({
    area: true,
    edificio: true,
    punto_interes: true,
    via: true,
  });

  const selectedKey = selected ? featureKey(selected) : null;
  const tile = resolveTileConfig(
    (import.meta as unknown as { env?: Record<string, string | undefined> }).env
  );

  // Guarantees zero duplicate rendering of any pending/selected geometry
  const { layerFeatures: pendingToRender, isolatedSelected } = isLocalMode
    ? selectRenderedPending(
        layers.candidato_pendiente,
        showPendingLayer,
        selected
      )
    : { layerFeatures: [], isolatedSelected: null };

  const toggleLayer = (layer: BaseLayerKey) =>
    setVisibility((prev) => ({ ...prev, [layer]: !prev[layer] }));

  return (
    <div className="map-shell">
      {tileError && (
        <div role="alert" className="tile-warning">
          No se pudieron cargar algunas teselas del mapa base. Las capas
          vectoriales siguen disponibles.
        </div>
      )}
      <MapContainer
        center={UAGRM_CENTER}
        zoom={14}
        className="map"
        preferCanvas
        zoomControl={false}
        attributionControl={false}
      >
        <TileLayer
          attribution={tile.attribution}
          url={tile.url}
          maxZoom={tile.maxZoom}
          maxNativeZoom={tile.maxNativeZoom}
          subdomains={tile.subdomains}
          eventHandlers={{
            tileerror: () => setTileError(true),
            tileload: () => setTileError(false),
          }}
        />
        {tile.referenceUrl && (
          <TileLayer
            url={tile.referenceUrl}
            maxZoom={tile.maxZoom}
            maxNativeZoom={tile.maxNativeZoom}
            subdomains={tile.subdomains}
            opacity={0.92}
          />
        )}

        {visibility.area && (
          <MapLayers
            features={layers.area}
            layerKind="area"
            selectedKey={selectedKey}
            onSelect={onSelect}
          />
        )}
        {visibility.edificio && (
          <MapLayers
            features={layers.edificio}
            layerKind="edificio"
            selectedKey={selectedKey}
            onSelect={onSelect}
          />
        )}
        {visibility.punto_interes && (
          <MapLayers
            features={layers.punto_interes}
            layerKind="punto_interes"
            selectedKey={selectedKey}
            onSelect={onSelect}
          />
        )}
        {visibility.via && (
          <MapLayers
            features={layers.via}
            layerKind="via"
            selectedKey={selectedKey}
            onSelect={onSelect}
          />
        )}

        {isLocalMode && showBoundariesLayer && boundaries.length > 0 && (
          <MapLayers
            features={boundaries}
            layerKind="limite_candidato"
            selectedKey={selectedKey}
            onSelect={onSelect}
          />
        )}

        {isLocalMode && pendingToRender.length > 0 && (
          <MapLayers
            features={pendingToRender}
            layerKind="candidato_pendiente"
            selectedKey={selectedKey}
            onSelect={onSelect}
          />
        )}

        {isLocalMode && isolatedSelected && (
          <MapLayers
            features={[isolatedSelected]}
            layerKind="candidato_pendiente"
            selectedKey={selectedKey}
            onSelect={onSelect}
          />
        )}

        {showImportedLayer && importedFeatures.length > 0 && (
          <MapLayers
            features={importedFeatures}
            layerKind="capa_importada"
            selectedKey={selectedKey}
            showLabels={showImportedLabels}
            onSelect={onSelect}
          />
        )}

        <MapControls
          visibility={visibility}
          counts={{
            area: layers.area.length,
            edificio: layers.edificio.length,
            punto_interes: layers.punto_interes.length,
            via: layers.via.length,
          }}
          onToggleLayer={toggleLayer}
        />

        <ViewportController command={viewportCommand} />
      </MapContainer>
    </div>
  );
}

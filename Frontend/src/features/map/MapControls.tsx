import { useEffect, useRef, useState } from 'react';
import { useMap } from 'react-leaflet';
import L from 'leaflet';
import { Crosshair, Layers, Map as MapIcon, Minus, Plus } from 'lucide-react';
import {
  BASEMAP_OPTIONS,
  layerAccentColor,
  type BasemapId,
} from './mapConfig';

export type BaseLayerKey = 'area' | 'edificio' | 'punto_interes' | 'via';

export type LayerVisibility = Record<BaseLayerKey, boolean>;

type MapControlsProps = {
  basemap: BasemapId;
  onBasemapChange: (basemap: BasemapId) => void;
  visibility: LayerVisibility;
  counts: Record<BaseLayerKey, number>;
  onToggleLayer: (layer: BaseLayerKey) => void;
  isLocalMode?: boolean;
  showPendingLayer?: boolean;
  pendingCount?: number;
  onTogglePendingLayer?: () => void;
  showBoundariesLayer?: boolean;
  boundariesCount?: number;
  onToggleBoundariesLayer?: () => void;
  hasImportedLayer?: boolean;
  showImportedLayer?: boolean;
  importedCount?: number;
  onToggleImportedLayer?: () => void;
};

const LAYER_ROWS: { key: BaseLayerKey; label: string }[] = [
  { key: 'area', label: 'Campos deportivos' },
  { key: 'edificio', label: 'Edificios deportivos' },
  { key: 'punto_interes', label: 'Accesos y puntos' },
  { key: 'via', label: 'Senderos y vías' },
];

export default function MapControls({
  basemap,
  onBasemapChange,
  visibility,
  counts,
  onToggleLayer,
  isLocalMode = false,
  showPendingLayer = false,
  pendingCount = 0,
  onTogglePendingLayer,
  showBoundariesLayer = true,
  boundariesCount = 0,
  onToggleBoundariesLayer,
  hasImportedLayer = false,
  showImportedLayer = true,
  importedCount = 0,
  onToggleImportedLayer,
}: MapControlsProps) {
  const map = useMap();
  const rootRef = useRef<HTMLDivElement | null>(null);
  const [open, setOpen] = useState(false);
  const [locating, setLocating] = useState(false);
  const [locateError, setLocateError] = useState<string | null>(null);

  useEffect(() => {
    const node = rootRef.current;
    if (!node) return;
    L.DomEvent.disableClickPropagation(node);
    L.DomEvent.disableScrollPropagation(node);
  }, []);

  useEffect(() => {
    const handleFound = () => {
      setLocating(false);
      setLocateError(null);
    };
    const handleError = () => {
      // Do NOT force map.flyTo(UAGRM_CENTER): preserves active sede framing without contradictory movement
      setLocating(false);
      setLocateError('No se pudo obtener tu ubicación.');
      window.setTimeout(() => setLocateError(null), 3500);
    };
    map.on('locationfound', handleFound);
    map.on('locationerror', handleError);
    return () => {
      map.off('locationfound', handleFound);
      map.off('locationerror', handleError);
    };
  }, [map]);

  useEffect(() => {
    if (!open) return;
    const handlePointerDown = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false);
    };
    document.addEventListener('pointerdown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  const handleLocate = () => {
    setLocateError(null);
    setLocating(true);
    map.locate({ setView: true, maxZoom: 17, enableHighAccuracy: true });
    window.setTimeout(() => setLocating(false), 6000);
  };

  const nextBasemap: BasemapId = basemap === 'osm' ? 'esri_dark' : 'osm';

  return (
    <div className="map-controls" ref={rootRef} aria-label="Controles del mapa">
      <div className="control-cluster glass">
        <button
          type="button"
          className="map-control-btn"
          onClick={() => map.zoomIn()}
          aria-label="Acercar mapa"
          title="Acercar"
        >
          <Plus size={17} />
        </button>
        <div className="control-divider" aria-hidden="true" />
        <button
          type="button"
          className="map-control-btn"
          onClick={() => map.zoomOut()}
          aria-label="Alejar mapa"
          title="Alejar"
        >
          <Minus size={17} />
        </button>
      </div>

      <div className="control-single glass">
        <button
          type="button"
          className={`map-control-btn${locating ? ' is-locating' : ''}`}
          onClick={handleLocate}
          aria-label="Centrar en mi ubicación"
          title={locateError || 'Mi ubicación'}
        >
          <Crosshair size={17} />
        </button>
      </div>

      <div className="control-single glass">
        <button
          type="button"
          className={`map-control-btn${basemap === 'esri_dark' ? ' is-active' : ''}`}
          onClick={() => onBasemapChange(nextBasemap)}
          aria-label={`Cambiar mapa base a ${nextBasemap === 'osm' ? 'OpenStreetMap' : 'Esri Dark Gray'}`}
          title={`Mapa base: ${basemap === 'osm' ? 'OpenStreetMap (clic para Esri Oscuro)' : 'Esri Oscuro (clic para OpenStreetMap)'}`}
        >
          <MapIcon size={16} />
        </button>
      </div>

      <div className="control-single glass control-anchor">
        <button
          type="button"
          className="map-control-btn"
          aria-expanded={open}
          aria-controls="map-layers-popover"
          onClick={() => setOpen((value) => !value)}
          aria-label="Capas y mapa base"
          title="Capas y mapa base"
        >
          <Layers size={17} />
        </button>

        {open && (
          <div
            className="layers-popover glass-strong"
            id="map-layers-popover"
            role="dialog"
            aria-label="Capas y mapa base"
          >
            <p className="layers-popover__title">Mapa base (referencia visual)</p>
            <div
              className="basemap-switcher"
              role="radiogroup"
              aria-label="Seleccionar proveedor del mapa base"
            >
              {BASEMAP_OPTIONS.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  role="radio"
                  aria-checked={basemap === opt.id}
                  className={`basemap-opt${basemap === opt.id ? ' is-active' : ''}`}
                  title={opt.note}
                  onClick={() => onBasemapChange(opt.id)}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            <div className="control-divider" aria-hidden="true" />
            <p className="layers-popover__title">Capas vectoriales</p>

            {LAYER_ROWS.map((row) => {
              const color = layerAccentColor(row.key, basemap);
              return (
                <button
                  key={row.key}
                  type="button"
                  className="layer-row"
                  role="switch"
                  aria-checked={visibility[row.key]}
                  onClick={() => onToggleLayer(row.key)}
                >
                  <span
                    className="layer-row__swatch"
                    style={{ backgroundColor: color, color }}
                    aria-hidden="true"
                  />
                  <span className="layer-row__label">{row.label}</span>
                  <span className="layer-row__count">{counts[row.key]}</span>
                  <span className="switch" aria-hidden="true" />
                </button>
              );
            })}

            {isLocalMode && onTogglePendingLayer && (
              <button
                type="button"
                className="layer-row"
                role="switch"
                aria-checked={showPendingLayer}
                onClick={onTogglePendingLayer}
              >
                <span
                  className="layer-row__swatch"
                  style={{
                    backgroundColor: layerAccentColor('candidato_pendiente', basemap),
                    color: layerAccentColor('candidato_pendiente', basemap),
                  }}
                  aria-hidden="true"
                />
                <span className="layer-row__label">Pendientes (trabajo)</span>
                <span className="layer-row__count">{pendingCount}</span>
                <span className="switch" aria-hidden="true" />
              </button>
            )}

            {isLocalMode && onToggleBoundariesLayer && (
              <button
                type="button"
                className="layer-row"
                role="switch"
                aria-checked={showBoundariesLayer}
                onClick={onToggleBoundariesLayer}
              >
                <span
                  className="layer-row__swatch"
                  style={{
                    backgroundColor: layerAccentColor('limite_candidato', basemap),
                    color: layerAccentColor('limite_candidato', basemap),
                  }}
                  aria-hidden="true"
                />
                <span className="layer-row__label">Límites OSM (ref.)</span>
                <span className="layer-row__count">{boundariesCount}</span>
                <span className="switch" aria-hidden="true" />
              </button>
            )}

            {hasImportedLayer && onToggleImportedLayer && (
              <button
                type="button"
                className="layer-row"
                role="switch"
                aria-checked={showImportedLayer}
                onClick={onToggleImportedLayer}
              >
                <span
                  className="layer-row__swatch"
                  style={{
                    backgroundColor: layerAccentColor('capa_importada', basemap),
                    color: layerAccentColor('capa_importada', basemap),
                  }}
                  aria-hidden="true"
                />
                <span className="layer-row__label">Capa importada (local)</span>
                <span className="layer-row__count">{importedCount}</span>
                <span className="switch" aria-hidden="true" />
              </button>
            )}
          </div>
        )}
      </div>

      {locateError && (
        <div role="status" className="locate-toast glass-strong">
          {locateError}
        </div>
      )}
    </div>
  );
}

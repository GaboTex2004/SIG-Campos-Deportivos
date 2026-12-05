import { useEffect, useRef, useState } from 'react';
import { useMap } from 'react-leaflet';
import L from 'leaflet';
import { Crosshair, Layers, Minus, Plus } from 'lucide-react';
import { DEFAULT_COLORS, UAGRM_CENTER } from './mapConfig';

export type BaseLayerKey = 'area' | 'edificio' | 'punto_interes' | 'via';

export type LayerVisibility = Record<BaseLayerKey, boolean>;

type MapControlsProps = {
  visibility: LayerVisibility;
  counts: Record<BaseLayerKey, number>;
  onToggleLayer: (layer: BaseLayerKey) => void;
};

const LAYER_ROWS: { key: BaseLayerKey; label: string }[] = [
  { key: 'area', label: 'Campos deportivos' },
  { key: 'edificio', label: 'Edificios deportivos' },
  { key: 'punto_interes', label: 'Accesos y puntos' },
  { key: 'via', label: 'Senderos y vías' },
];

export default function MapControls({
  visibility,
  counts,
  onToggleLayer,
}: MapControlsProps) {
  const map = useMap();
  const rootRef = useRef<HTMLDivElement | null>(null);
  const [open, setOpen] = useState(false);
  const [locating, setLocating] = useState(false);

  useEffect(() => {
    const node = rootRef.current;
    if (!node) return;
    L.DomEvent.disableClickPropagation(node);
    L.DomEvent.disableScrollPropagation(node);
  }, []);

  useEffect(() => {
    const handleFound = () => setLocating(false);
    const handleError = () => {
      setLocating(false);
      map.flyTo(UAGRM_CENTER, 15, { duration: 0.8 });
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
    setLocating(true);
    map.locate({ setView: true, maxZoom: 17, enableHighAccuracy: true });
    window.setTimeout(() => setLocating(false), 6000);
  };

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
          title="Mi ubicación"
        >
          <Crosshair size={17} />
        </button>
      </div>

      <div className="control-single glass control-anchor">
        <button
          type="button"
          className="map-control-btn"
          aria-expanded={open}
          aria-controls="map-layers-popover"
          onClick={() => setOpen((value) => !value)}
          aria-label="Mostrar capas del mapa"
          title="Capas"
        >
          <Layers size={17} />
        </button>

        {open && (
          <div
            className="layers-popover glass-strong"
            id="map-layers-popover"
            role="dialog"
            aria-label="Capas del mapa"
          >
            <p className="layers-popover__title">Capas del mapa</p>
            {LAYER_ROWS.map((row) => (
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
                  style={{
                    backgroundColor: DEFAULT_COLORS[row.key],
                    color: DEFAULT_COLORS[row.key],
                  }}
                  aria-hidden="true"
                />
                <span className="layer-row__label">{row.label}</span>
                <span className="layer-row__count">{counts[row.key]}</span>
                <span className="switch" aria-hidden="true" />
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

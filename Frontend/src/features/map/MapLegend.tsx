import { DEFAULT_LEGEND } from './mapConfig';
import type { LegendItem } from '../sports/sports.types';

export default function MapLegend({ items }: { items?: LegendItem[] }) {
  const entries = items && items.length > 0 ? items : DEFAULT_LEGEND;
  return (
    <div className="legend" aria-label="Leyenda cartográfica">
      <div className="legend-items">
        {entries.map((item) => (
          <span key={`${item.capa}-${item.categoria}`} className="legend-item">
            <span
              className={`swatch swatch-${item.capa}`}
              style={{
                backgroundColor:
                  item.capa === 'limite_candidato' ? 'transparent' : item.color,
                borderColor: item.color,
              }}
              aria-hidden="true"
            />
            {item.categoria.replace(/_/g, ' ')}
          </span>
        ))}
      </div>
      <small>WGS84 · EPSG:4326</small>
    </div>
  );
}

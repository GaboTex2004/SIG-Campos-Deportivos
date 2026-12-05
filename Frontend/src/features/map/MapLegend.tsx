import {
  DEFAULT_COLORS,
  DEFAULT_LEGEND,
  resolveTileConfig,
} from './mapConfig';
import type { LegendItem } from '../sports/sports.types';

export default function MapLegend({ items }: { items?: LegendItem[] }) {
  const entries = items && items.length > 0 ? items : DEFAULT_LEGEND;
  const tile = resolveTileConfig(
    (import.meta as unknown as { env?: Record<string, string | undefined> }).env
  );

  return (
    <div className="map-legend glass" aria-label="Leyenda cartográfica">
      <div className="legend-items">
        {entries.map((item) => {
          const color = DEFAULT_COLORS[item.capa] || item.color;
          return (
            <span
              key={`${item.capa}-${item.categoria}`}
              className="legend-item"
              title={item.categoria}
            >
              <span
                className={`legend-mark legend-mark--${item.capa}`}
                style={{ color }}
                aria-hidden="true"
              />
              {item.categoria.replace(/_/g, ' ')}
            </span>
          );
        })}
      </div>
      <span
        className="legend-source"
        dangerouslySetInnerHTML={{ __html: tile.attribution }}
      />
    </div>
  );
}

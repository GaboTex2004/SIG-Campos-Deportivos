import { RotateCcw } from 'lucide-react';
import type { LayerKind } from '../sports/sports.types';
import type { FacetOption } from '../../shared/utils/filter';

const BASE_LAYER_LABELS: { value: LayerKind; label: string }[] = [
  { value: 'area', label: 'Campos' },
  { value: 'edificio', label: 'Edificios' },
  { value: 'punto_interes', label: 'Accesos' },
  { value: 'via', label: 'Senderos' },
];

type FilterPanelProps = {
  layer: LayerKind | '';
  status: '' | 'confirmado' | 'pendiente';
  sede: string;
  categoria: string;
  sport: string;
  isLocalMode: boolean;
  sedes: FacetOption[];
  categories: FacetOption[];
  sports: FacetOption[];
  notice?: string | null;
  onLayer: (layer: LayerKind | '') => void;
  onStatus: (status: '' | 'confirmado' | 'pendiente') => void;
  onSede: (sede: string) => void;
  onCategoria: (categoria: string) => void;
  onSport: (sport: string) => void;
  onClear: () => void;
};

export default function FilterPanel({
  layer,
  status,
  sede,
  categoria,
  sport,
  isLocalMode,
  sedes,
  categories,
  sports,
  notice,
  onLayer,
  onStatus,
  onSede,
  onCategoria,
  onSport,
  onClear,
}: FilterPanelProps) {
  const layerOptions = isLocalMode
    ? [
        ...BASE_LAYER_LABELS,
        { value: 'candidato_pendiente' as LayerKind, label: 'Candidatos' },
      ]
    : BASE_LAYER_LABELS;

  const hasSelection = Boolean(
    layer || status || sede || categoria || sport
  );

  return (
    <div className="filter-stack">
      <div className="filter-section" role="group" aria-label="Filtrar por capa">
        <span className="filter-label">
          Capa
          {hasSelection && (
            <button type="button" className="link-btn" onClick={onClear}>
              <RotateCcw size={11} aria-hidden="true" />
              Limpiar
            </button>
          )}
        </span>
        <div className="filter-row">
          <button
            type="button"
            className="chip"
            aria-pressed={layer === ''}
            onClick={() => onLayer('')}
          >
            Todas
          </button>
          {layerOptions.map((item) => (
            <button
              key={item.value}
              type="button"
              className={`chip${
                item.value === 'candidato_pendiente' ? ' chip--amber' : ''
              }`}
              aria-pressed={layer === item.value}
              onClick={() =>
                onLayer(layer === item.value ? '' : item.value)
              }
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {sports.length > 0 && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar por deporte"
        >
          <span className="filter-label">Deporte</span>
          <div className="filter-scroll">
            {sports.map((option) => (
              <button
                key={option.code}
                type="button"
                className="chip"
                aria-pressed={sport === option.code}
                onClick={() =>
                  onSport(sport === option.code ? '' : option.code)
                }
                disabled={option.count === 0 && sport !== option.code}
              >
                {option.label}
                <span className="chip__count">{option.count}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {sedes.length > 0 && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar por sede"
        >
          <span className="filter-label">Sede</span>
          <div className="filter-row">
            {sedes.map((option) => (
              <button
                key={option.code}
                type="button"
                className="chip chip--ghost"
                aria-pressed={sede === option.code}
                title={option.label}
                onClick={() =>
                  onSede(sede === option.code ? '' : option.code)
                }
              >
                {option.code}
                <span className="chip__count">{option.count}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {categories.length > 0 && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar por categoría"
        >
          <span className="filter-label">Categoría</span>
          <div className="filter-row">
            {categories.map((option) => (
              <button
                key={option.code}
                type="button"
                className="chip"
                aria-pressed={categoria === option.code}
                onClick={() =>
                  onCategoria(categoria === option.code ? '' : option.code)
                }
                disabled={option.count === 0 && categoria !== option.code}
              >
                {option.label}
                <span className="chip__count">{option.count}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {isLocalMode && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar por estado de verificación"
        >
          <span className="filter-label">Estado</span>
          <div className="filter-row">
            <button
              type="button"
              className="chip"
              aria-pressed={status === ''}
              onClick={() => onStatus('')}
            >
              Todos
            </button>
            <button
              type="button"
              className="chip"
              aria-pressed={status === 'confirmado'}
              onClick={() =>
                onStatus(status === 'confirmado' ? '' : 'confirmado')
              }
            >
              Confirmados
            </button>
            <button
              type="button"
              className="chip chip--amber"
              aria-pressed={status === 'pendiente'}
              onClick={() =>
                onStatus(status === 'pendiente' ? '' : 'pendiente')
              }
            >
              Pendientes
            </button>
          </div>
        </div>
      )}

      {notice && (
        <p role="status" className="filter-notice">
          {notice}
        </p>
      )}
    </div>
  );
}

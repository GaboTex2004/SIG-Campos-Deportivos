import { Compass, RotateCcw } from 'lucide-react';
import type { LayerKind, SourceViewMode } from '../sports/sports.types';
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
  sourceView: SourceViewMode;
  sede: string;
  categoria: string;
  sport: string;
  isLocalMode: boolean;
  sourceCounts?: {
    reconciled: number;
    osm: number;
    manual: number;
    all: number;
  };
  sedes: FacetOption[];
  categories: FacetOption[];
  sports: FacetOption[];
  notice?: string | null;
  onLayer: (layer: LayerKind | '') => void;
  onStatus: (status: '' | 'confirmado' | 'pendiente') => void;
  onSourceView: (sourceView: SourceViewMode) => void;
  onSede: (sede: string) => void;
  onShowAllSedes: () => void;
  onCategoria: (categoria: string) => void;
  onSport: (sport: string) => void;
  onClear: () => void;
};

export default function FilterPanel({
  layer,
  status,
  sourceView,
  sede,
  categoria,
  sport,
  isLocalMode,
  sourceCounts,
  sedes,
  categories,
  sports,
  notice,
  onLayer,
  onStatus,
  onSourceView,
  onSede,
  onShowAllSedes,
  onCategoria,
  onSport,
  onClear,
}: FilterPanelProps) {
  const layerOptions = isLocalMode
    ? [
        ...BASE_LAYER_LABELS,
        { value: 'candidato_pendiente' as LayerKind, label: 'Pendientes' },
      ]
    : BASE_LAYER_LABELS;

  const hasSelection = Boolean(
    layer ||
      status ||
      sede ||
      categoria ||
      sport ||
      (isLocalMode && sourceView !== 'reconciled')
  );

  const sourceOptions: {
    value: SourceViewMode;
    label: string;
    count?: number;
    tone?: string;
    title: string;
  }[] = [
    {
      value: 'reconciled',
      label: 'Conciliado',
      count: sourceCounts?.reconciled,
      tone: 'chip--source',
      title: 'Inventario único conciliado (15 digitalizaciones + 15 OSM sin solapes)',
    },
    {
      value: 'osm',
      label: 'Solo OSM',
      count: sourceCounts?.osm,
      tone: 'chip--amber',
      title: 'Registros de origen OpenStreetMap (Overpass API · ODbL)',
    },
    {
      value: 'digitalizacion_manual',
      label: 'Digitalización',
      count: sourceCounts?.manual,
      tone: 'chip--manual',
      title: 'Digitalizaciones manuales (Google Earth Pro · Grupo 18)',
    },
    {
      value: '',
      label: 'Todos (origen)',
      count: sourceCounts?.all,
      tone: 'chip--ghost',
      title: 'Todos los registros de origen sin conciliar (incluye solapes OSM)',
    },
  ];

  return (
    <div className="filter-stack">
      {isLocalMode && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar por fuente de datos"
        >
          <span className="filter-label">
            Fuente / Vista
            {hasSelection && (
              <button type="button" className="link-btn" onClick={onClear}>
                <RotateCcw size={11} aria-hidden="true" />
                Limpiar
              </button>
            )}
          </span>
          <div className="filter-row">
            {sourceOptions.map((opt) => (
              <button
                key={opt.value || 'all'}
                type="button"
                className={`chip${opt.tone ? ` ${opt.tone}` : ''}`}
                aria-pressed={sourceView === opt.value}
                title={opt.title}
                onClick={() => onSourceView(opt.value)}
              >
                {opt.label}
                {typeof opt.count === 'number' && (
                  <span className="chip__count">{opt.count}</span>
                )}
              </button>
            ))}
          </div>
        </div>
      )}

      {sedes.length > 0 && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar y centrar por sede universitaria"
        >
          <span className="filter-label">
            <span className="filter-label__lead">
              <Compass size={12} aria-hidden="true" />
              Sede / Recinto
            </span>
            {!isLocalMode && hasSelection && (
              <button type="button" className="link-btn" onClick={onClear}>
                <RotateCcw size={11} aria-hidden="true" />
                Limpiar
              </button>
            )}
          </span>
          <div className="filter-row">
            <button
              type="button"
              className="chip chip--ghost"
              aria-pressed={sede === ''}
              onClick={onShowAllSedes}
            >
              Ver todas
            </button>
            {sedes.map((option) => (
              <button
                key={option.code}
                type="button"
                className="chip chip--ghost"
                aria-pressed={sede === option.code}
                title={option.label}
                onClick={() => onSede(option.code)}
              >
                {option.code}
                <span className="chip__count">{option.count}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {sports.length > 0 && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar por deporte"
        >
          <span className="filter-label">Deporte</span>
          <div className="filter-scroll">
            {sports.map((option) => {
              const active = sport === option.code;
              const isEmpty = option.count === 0 && !active;
              return (
                <button
                  key={option.code}
                  type="button"
                  className={`chip${isEmpty ? ' chip--empty' : ''}`}
                  aria-pressed={active}
                  onClick={() => onSport(active ? '' : option.code)}
                >
                  {option.label}
                  <span className="chip__count">{option.count}</span>
                </button>
              );
            })}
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
            {categories.map((option) => {
              const active = categoria === option.code;
              const isEmpty = option.count === 0 && !active;
              return (
                <button
                  key={option.code}
                  type="button"
                  className={`chip${isEmpty ? ' chip--empty' : ''}`}
                  aria-pressed={active}
                  onClick={() => onCategoria(active ? '' : option.code)}
                >
                  {option.label}
                  <span className="chip__count">{option.count}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      <div className="filter-section" role="group" aria-label="Filtrar por capa">
        <span className="filter-label">Capa geográfica</span>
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
              onClick={() => onLayer(layer === item.value ? '' : item.value)}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {isLocalMode && (
        <div
          className="filter-section"
          role="group"
          aria-label="Filtrar por estado de verificación"
        >
          <span className="filter-label">Estado de verificación</span>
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

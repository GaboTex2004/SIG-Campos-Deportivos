import type { LayerKind, SourceViewMode } from '../sports/sports.types';
import type { FacetOption } from '../../shared/utils/filter';

const BASE_LAYER_LABELS: { value: LayerKind; label: string }[] = [
  { value: 'area', label: 'Campos deportivos confirmados' },
  { value: 'edificio', label: 'Edificios deportivos confirmados' },
  { value: 'punto_interes', label: 'Accesos y puntos de interés' },
  { value: 'via', label: 'Senderos y vías' },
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
  onCategoria,
  onSport,
  onClear,
}: FilterPanelProps) {
  const layerOptions = isLocalMode
    ? [
        ...BASE_LAYER_LABELS,
        {
          value: 'candidato_pendiente' as LayerKind,
          label: 'Candidatos y digitalizaciones pendientes (local)',
        },
      ]
    : BASE_LAYER_LABELS;

  return (
    <>
      {isLocalMode && (
        <label>
          Fuente / Vista de inventario
          <select
            value={sourceView}
            onChange={(e) => onSourceView(e.target.value as SourceViewMode)}
          >
            <option value="reconciled">
              Conciliado único sin duplicados
              {sourceCounts ? ` (${sourceCounts.reconciled})` : ''}
            </option>
            <option value="osm">
              Solo OpenStreetMap (ODbL)
              {sourceCounts ? ` (${sourceCounts.osm})` : ''}
            </option>
            <option value="digitalizacion_manual">
              Solo Digitalización manual (Google Earth)
              {sourceCounts ? ` (${sourceCounts.manual})` : ''}
            </option>
            <option value="">
              Todos los registros de origen
              {sourceCounts ? ` (${sourceCounts.all})` : ''}
            </option>
          </select>
        </label>
      )}

      <label>
        Sede / Recinto
        <select value={sede} onChange={(e) => onSede(e.target.value)}>
          <option value="">Todas las sedes</option>
          {sedes.map((s) => (
            <option key={s.code} value={s.code}>
              {s.label} ({s.count})
            </option>
          ))}
        </select>
      </label>

      <label>
        Deporte practicado
        <select value={sport} onChange={(e) => onSport(e.target.value)}>
          <option value="">Todos los deportes</option>
          {sports.map((sp) => (
            <option key={sp.code} value={sp.code}>
              {sp.label} ({sp.count})
            </option>
          ))}
        </select>
      </label>

      <label>
        Categoría de instalación
        <select value={categoria} onChange={(e) => onCategoria(e.target.value)}>
          <option value="">Todas las categorías</option>
          {categories.map((c) => (
            <option key={c.code} value={c.code}>
              {c.label} ({c.count})
            </option>
          ))}
        </select>
      </label>

      <label>
        Capa geográfica
        <select
          value={layer}
          onChange={(e) => onLayer(e.target.value as LayerKind | '')}
        >
          <option value="">Todas las capas</option>
          {layerOptions.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>
      </label>

      {isLocalMode && (
        <label>
          Estado de verificación
          <select
            value={status}
            onChange={(e) =>
              onStatus(e.target.value as '' | 'confirmado' | 'pendiente')
            }
          >
            <option value="">Todos los estados</option>
            <option value="confirmado">Solo confirmados</option>
            <option value="pendiente">Solo pendientes de revisión</option>
          </select>
        </label>
      )}

      {notice && (
        <p role="status" className="filter-notice">
          {notice}
        </p>
      )}

      <button type="button" onClick={onClear}>
        Limpiar filtros
      </button>
    </>
  );
}

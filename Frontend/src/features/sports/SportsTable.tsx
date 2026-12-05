import type { SportsFeature } from './sports.types';
import {
  extractFeatureCategory,
  extractFeatureSports,
  featureKey,
} from '../../shared/utils/filter';
import {
  CATEGORY_LABELS,
  formatSportLabel,
} from '../../shared/utils/searchDictionary';

type SportsTableProps = {
  features: SportsFeature[];
  totalCount: number;
  emptyMessage?: string;
  selected?: SportsFeature | null;
  onSelect: (feature: SportsFeature) => void;
};

function formatMeasure(f: SportsFeature): string {
  const p = f.properties;
  const layer = p.layer || 'area';
  const geomType = p.geom_type || f.geometry.type;

  if (layer === 'candidato_pendiente') {
    const areaPart =
      geomType === 'Point'
        ? 'Sin superficie (punto)'
        : geomType === 'LineString'
          ? 'Sin superficie (línea)'
          : typeof p.area_m2_preliminar === 'number' &&
              Number.isFinite(p.area_m2_preliminar)
            ? `${p.area_m2_preliminar.toLocaleString('es-BO', { maximumFractionDigits: 2 })} m² (prelim.)`
            : 'Sin superficie';
    const relPart =
      p.origen_datos === 'digitalizacion_manual'
        ? 'Digitalización manual'
        : p.spatial_rel
          ? `${p.spatial_rel}${typeof p.distance_m === 'number' ? ` · ${p.distance_m} m` : ''}`
          : null;
    return relPart ? `${areaPart} · ${relPart}` : areaPart;
  }

  if (typeof p.area_m2 === 'number' && Number.isFinite(p.area_m2)) {
    return `${p.area_m2.toLocaleString('es-BO', { maximumFractionDigits: 2 })} m²`;
  }
  if (typeof p.longitud_m === 'number' && Number.isFinite(p.longitud_m)) {
    return `${p.longitud_m.toLocaleString('es-BO', { maximumFractionDigits: 2 })} m`;
  }
  return 'No registrado';
}

function originShortTag(f: SportsFeature): { label: string; cls: string } {
  const origin = f.properties.origen_datos;
  if (origin === 'digitalizacion_manual') {
    return { label: 'Digitalización', cls: 'tag--manual' };
  }
  if (origin === 'levantamiento_campo') {
    return { label: 'Campo', cls: 'tag--ok' };
  }
  if (origin === 'institucional') {
    return { label: 'Institucional', cls: 'tag--ok' };
  }
  return { label: 'OSM', cls: 'tag--osm' };
}

export default function SportsTable({
  features,
  totalCount,
  emptyMessage,
  selected,
  onSelect,
}: SportsTableProps) {
  const selectedKey = selected ? featureKey(selected) : null;

  return (
    <div className="table-wrap">
      <table className="data-table">
        <caption className="sr-only">
          Tabla de infraestructura · {features.length} mostrados de{' '}
          {totalCount} en la vista actual
        </caption>
        <thead>
          <tr>
            <th scope="col">Instalación</th>
            <th scope="col">Estado / Categoría</th>
            <th scope="col">Deportes</th>
            <th scope="col">Código / Fuente</th>
            <th scope="col">Sede</th>
            <th scope="col">Superficie / Relación</th>
          </tr>
        </thead>
        <tbody>
          {features.length === 0 ? (
            <tr>
              <td colSpan={6} className="empty-cell">
                {emptyMessage ||
                  'No se encontraron instalaciones que coincidan con los filtros seleccionados.'}
              </td>
            </tr>
          ) : (
            features.map((f) => {
              const p = f.properties;
              const key = featureKey(f);
              const isSelected = selectedKey === key;
              const isPending = p.layer === 'candidato_pendiente';
              const catCode = extractFeatureCategory(f);
              const catLabel =
                p.tipo_nombre ||
                p.categoria_nombre ||
                CATEGORY_LABELS[catCode] ||
                'No registrado';
              const sports = extractFeatureSports(f);
              const sportsText =
                sports.length > 0
                  ? sports.map(formatSportLabel).join(', ')
                  : 'No registrado';
              const origin = originShortTag(f);
              const displayCode = p.codigo || p.osm_id || '—';
              const secondaryOsm =
                p.osm_id && p.osm_id !== displayCode ? p.osm_id : null;

              return (
                <tr
                  key={key}
                  className={isSelected ? 'is-selected' : undefined}
                >
                  <td>
                    <button
                      type="button"
                      className="row-title"
                      onClick={() => onSelect(f)}
                      title={p.nombre || p.codigo || 'Instalación'}
                    >
                      {p.nombre || p.codigo || 'No registrado'}
                    </button>
                    {p.alerta_revision && (
                      <div className="sub-cell sub-cell--warn">
                        {p.alerta_revision}
                      </div>
                    )}
                  </td>
                  <td>
                    <span
                      className={`tag ${isPending ? 'tag--pending' : 'tag--ok'}`}
                    >
                      <span
                        className={`dot ${isPending ? 'dot--local' : 'dot--live'}`}
                        aria-hidden="true"
                      />
                      {isPending ? 'Pendiente' : 'Confirmado'}
                    </span>
                    <div className="sub-cell">{catLabel}</div>
                  </td>
                  <td>{sportsText}</td>
                  <td>
                    <div className="code-cell">
                      <span className="mono">{displayCode}</span>
                      <span className={`tag ${origin.cls}`}>
                        {origin.label}
                      </span>
                    </div>
                    {secondaryOsm && (
                      <div className="sub-cell mono">{secondaryOsm}</div>
                    )}
                  </td>
                  <td>{p.sede || '—'}</td>
                  <td>{formatMeasure(f)}</td>
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );
}

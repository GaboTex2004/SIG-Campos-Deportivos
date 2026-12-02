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
        : typeof p.area_m2_preliminar === 'number' && Number.isFinite(p.area_m2_preliminar)
          ? `${p.area_m2_preliminar.toLocaleString('es-BO', { maximumFractionDigits: 2 })} m² (prelim.)`
          : 'Sin superficie';
    const relPart = p.spatial_rel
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

export default function SportsTable({
  features,
  totalCount,
  selected,
  onSelect,
}: SportsTableProps) {
  const selectedKey = selected ? featureKey(selected) : null;

  return (
    <div className="table-wrap">
      <table>
        <caption>
          Tabla de infraestructura y candidatos · {features.length} mostrados de{' '}
          {totalCount} totales
        </caption>
        <thead>
          <tr>
            <th>Instalación</th>
            <th>Estado / Categoría</th>
            <th>Deportes</th>
            <th>OSM / Código</th>
            <th>Sede</th>
            <th>Superficie / Relación</th>
          </tr>
        </thead>
        <tbody>
          {features.length === 0 ? (
            <tr>
              <td colSpan={6} className="empty-cell">
                No se encontraron instalaciones que coincidan con los filtros
                seleccionados.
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
                p.categoria_nombre || CATEGORY_LABELS[catCode] || 'No registrado';
              const sports = extractFeatureSports(f);
              const sportsText =
                sports.length > 0
                  ? sports.map(formatSportLabel).join(', ')
                  : 'No registrado';

              return (
                <tr
                  key={key}
                  className={isSelected ? 'selected-row' : undefined}
                >
                  <td>
                    <button type="button" onClick={() => onSelect(f)}>
                      {p.nombre || p.codigo || 'No registrado'}
                    </button>
                  </td>
                  <td>
                    <span
                      className={`tag ${isPending ? 'tag-pending' : 'tag-confirmed'}`}
                    >
                      {isPending ? 'Pendiente' : 'Confirmado'}
                    </span>
                    <div className="sub-cell">{catLabel}</div>
                  </td>
                  <td>{sportsText}</td>
                  <td>{p.osm_id || p.codigo || 'No registrado'}</td>
                  <td>{p.sede || 'No registrado'}</td>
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

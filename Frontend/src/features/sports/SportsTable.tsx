import type { LayerKind, SportsFeature } from './sports.types';

const LAYER_SHORT: Record<LayerKind, string> = {
  area: 'Campo confirmado',
  edificio: 'Edificio confirmado',
  punto_interes: 'Acceso / Punto',
  via: 'Sendero / Vía',
  candidato_pendiente: 'Candidato pendiente',
  limite_candidato: 'Límite candidato',
};

type SportsTableProps = {
  features: SportsFeature[];
  selected?: SportsFeature | null;
  onSelect: (feature: SportsFeature) => void;
};

export default function SportsTable({
  features,
  selected,
  onSelect,
}: SportsTableProps) {
  return (
    <div className="table-wrap">
      <table>
        <caption>Tabla de infraestructura y trabajo · {features.length} resultados</caption>
        <thead>
          <tr>
            <th>Instalación</th>
            <th>Estado / Capa</th>
            <th>OSM / Código</th>
            <th>Sede / Recinto</th>
            <th>Tipo</th>
            <th>Medida / Relación</th>
          </tr>
        </thead>
        <tbody>
          {features.map((f) => {
            const p = f.properties;
            const layer = p.layer || 'area';
            const isSelected = selected?.properties.codigo === p.codigo;
            const isPending = layer === 'candidato_pendiente';
            const measure =
              p.area_m2 != null
                ? `${p.area_m2.toLocaleString('es-BO')} m²`
                : p.longitud_m != null
                  ? `${p.longitud_m.toLocaleString('es-BO')} m`
                  : p.spatial_rel
                    ? `${p.spatial_rel}${p.distance_m != null ? ` (${p.distance_m} m)` : ''}`
                    : 'No registrado';
            return (
              <tr
                key={`${layer}-${p.codigo}`}
                className={isSelected ? 'selected-row' : undefined}
              >
                <td>
                  <button type="button" onClick={() => onSelect(f)}>
                    {p.nombre || p.codigo}
                  </button>
                </td>
                <td>
                  <span className={`tag ${isPending ? 'tag-pending' : 'tag-confirmed'}`}>
                    {LAYER_SHORT[layer]}
                  </span>
                </td>
                <td>{p.osm_id || p.codigo}</td>
                <td>{p.sede || p.boundary_ref || 'No registrado'}</td>
                <td>{p.tipo_nombre || p.tipo || 'No registrado'}</td>
                <td>{measure}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

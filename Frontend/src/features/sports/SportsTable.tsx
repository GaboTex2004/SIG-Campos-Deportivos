import type { LayerKind, SportsFeature } from './sports.types';

const LAYER_SHORT: Record<LayerKind, string> = {
  area: 'Campo deportivo',
  edificio: 'Edificio',
  punto_interes: 'Acceso / Punto',
  via: 'Sendero / Vía',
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
        <caption>Tabla de infraestructura · {features.length} resultados</caption>
        <thead>
          <tr>
            <th>Instalación</th>
            <th>Capa</th>
            <th>Sede</th>
            <th>Tipo</th>
            <th>Medida</th>
          </tr>
        </thead>
        <tbody>
          {features.map((f) => {
            const p = f.properties;
            const layer = p.layer || 'area';
            const isSelected = selected?.properties.codigo === p.codigo;
            const measure =
              p.area_m2 != null
                ? `${p.area_m2.toLocaleString('es-BO')} m²`
                : p.longitud_m != null
                  ? `${p.longitud_m.toLocaleString('es-BO')} m`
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
                <td>{LAYER_SHORT[layer]}</td>
                <td>{p.sede || 'No registrado'}</td>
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

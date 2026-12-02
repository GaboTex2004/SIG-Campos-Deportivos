import type { LayerKind } from '../sports/sports.types';

const BASE_LAYER_LABELS: { value: LayerKind; label: string }[] = [
  { value: 'area', label: 'Campos deportivos confirmados' },
  { value: 'edificio', label: 'Edificios deportivos confirmados' },
  { value: 'punto_interes', label: 'Accesos y puntos de interés' },
  { value: 'via', label: 'Senderos y vías' },
];

type FilterPanelProps = {
  layer: LayerKind | '';
  sede: string;
  tipo: string;
  isLocalMode: boolean;
  sedes: { codigo: string; nombre?: string }[];
  tipos: { codigo: string; nombre?: string }[];
  onLayer: (layer: LayerKind | '') => void;
  onSede: (sede: string) => void;
  onTipo: (tipo: string) => void;
  onClear: () => void;
};

export default function FilterPanel({
  layer,
  sede,
  tipo,
  isLocalMode,
  sedes,
  tipos,
  onLayer,
  onSede,
  onTipo,
  onClear,
}: FilterPanelProps) {
  const layerOptions = isLocalMode
    ? [
        ...BASE_LAYER_LABELS,
        {
          value: 'candidato_pendiente' as LayerKind,
          label: 'Candidatos pendientes (local)',
        },
      ]
    : BASE_LAYER_LABELS;

  return (
    <>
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
      <label>
        Sede / Recinto
        <select value={sede} onChange={(e) => onSede(e.target.value)}>
          <option value="">Todas las sedes</option>
          {sedes.map((s) => (
            <option key={s.codigo} value={s.codigo}>
              {s.nombre ? `${s.codigo} — ${s.nombre}` : s.codigo}
            </option>
          ))}
        </select>
      </label>
      <label>
        Categoría / Tipo
        <select value={tipo} onChange={(e) => onTipo(e.target.value)}>
          <option value="">Todas las categorías</option>
          {tipos.map((t) => (
            <option key={t.codigo} value={t.codigo}>
              {t.nombre || t.codigo}
            </option>
          ))}
        </select>
      </label>
      <button type="button" onClick={onClear}>
        Limpiar filtros
      </button>
    </>
  );
}

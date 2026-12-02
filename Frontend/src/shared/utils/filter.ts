import type { LayerKind, SportsFeature } from '../../features/sports/sports.types';

export function normalizeText(value: string): string {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLocaleLowerCase()
    .trim();
}

export function filterSports(
  features: SportsFeature[],
  q: string,
  sede: string,
  tipo: string,
  layer: LayerKind | '' = ''
): SportsFeature[] {
  const query = normalizeText(q);
  return features.filter((f) => {
    const p = f.properties;
    const featureLayer = p.layer || 'area';
    if (layer && featureLayer !== layer) return false;
    if (sede && p.sede !== sede) return false;
    if (tipo && p.tipo !== tipo) return false;
    if (!query) return true;
    const haystack = [
      p.nombre || '',
      p.codigo || '',
      p.osm_id || '',
      p.tipo || '',
      p.tipo_nombre || '',
      p.sede || '',
      p.sede_nombre || '',
      p.boundary_ref || '',
      p.sport || '',
      p.leisure || '',
      ...(p.alias || []),
    ]
      .map(normalizeText)
      .join(' ');
    return haystack.includes(query);
  });
}

export function groupByLayer(features: SportsFeature[]): Record<LayerKind, SportsFeature[]> {
  const grouped: Record<LayerKind, SportsFeature[]> = {
    area: [],
    edificio: [],
    punto_interes: [],
    via: [],
    candidato_pendiente: [],
    limite_candidato: [],
  };
  for (const f of features) {
    const layer = f.properties.layer || 'area';
    grouped[layer].push(f);
  }
  return grouped;
}

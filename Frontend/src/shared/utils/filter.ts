import type {
  LayerKind,
  SourceViewMode,
  SportsFeature,
} from '../../features/sports/sports.types';
import {
  CATEGORY_LABELS,
  CATEGORY_SYNONYMS,
  SEDE_SYNONYMS,
  SPORT_LABELS,
  SPORT_SYNONYMS,
} from './searchDictionary';

export type FilterCriteria = {
  q?: string;
  sede?: string;
  categoria?: string;
  sport?: string;
  layer?: LayerKind | '';
  status?: '' | 'confirmado' | 'pendiente';
  sourceView?: SourceViewMode;
};

export function featureKey(feature: SportsFeature): string {
  const layer = feature.properties.layer || 'area';
  if (layer === 'capa_importada' && feature.id) {
    return String(feature.id);
  }
  const id =
    feature.properties.record_id ||
    feature.properties.codigo ||
    feature.properties.osm_id ||
    String(feature.id || '');
  return `${layer}::${id}`;
}

export function extractFeatureOrigin(feature: SportsFeature): string {
  const p = feature.properties;
  if (p.origen_datos) return p.origen_datos;
  if (p.layer === 'capa_importada') return 'archivo_importado';
  const rec = p.record_id || p.codigo || '';
  if (typeof rec === 'string' && rec.startsWith('survey/')) {
    return 'digitalizacion_manual';
  }
  return 'osm';
}

export function filterBoundariesBySede(
  boundaries: SportsFeature[],
  sede: string
): SportsFeature[] {
  const cleanSede = (sede || '').trim();
  if (!cleanSede) return boundaries;
  return boundaries.filter(
    (b) => (b.properties.sede || b.properties.codigo || '') === cleanSede
  );
}

export function normalizeText(value: string): string {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLocaleLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

function tokenize(value: string): string[] {
  const norm = normalizeText(value);
  if (!norm) return [];
  return norm
    .split(/[\s,;:()—–-]+/)
    .map((t) => t.trim())
    .filter(Boolean);
}

export function extractFeatureSports(feature: SportsFeature): string[] {
  const p = feature.properties;
  if (Array.isArray(p.sports) && p.sports.length > 0) {
    return p.sports.map((s) => s.trim().toLowerCase()).filter(Boolean);
  }
  if (p.sport) {
    return p.sport
      .split(';')
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean);
  }
  // Map common-model confirmed area types without inventing sports for multi
  if (p.tipo === 'CANCHA_FUTBOL') return ['soccer'];
  if (p.tipo === 'PISTA_ATLETISMO') return ['running'];
  if (p.tipo === 'CANCHA_MULTIPLE') return ['multi'];
  return [];
}

export function extractFeatureCategory(feature: SportsFeature): string {
  const p = feature.properties;
  if (p.categoria) return p.categoria.toUpperCase();
  if (p.leisure === 'pitch') return 'CANCHA';
  if (p.leisure === 'swimming_pool') return 'PISCINA';
  if (p.leisure === 'stadium') return 'ESTADIO';
  if (p.leisure === 'sports_centre') return 'CENTRO_DEPORTIVO';
  if (p.leisure === 'track') return 'PISTA';
  if (p.leisure === 'fitness_station') return 'ESTACION_FITNESS';
  if (p.layer === 'edificio') return 'EDIFICIO_DEPORTIVO';
  if (p.tipo === 'PISCINA') return 'PISCINA';
  if (p.tipo === 'PISTA_ATLETISMO') return 'PISTA';
  if (p.tipo) return p.tipo.toUpperCase();
  return 'DEPORTIVO';
}

export function extractFeatureStatus(
  feature: SportsFeature
): 'confirmado' | 'pendiente' {
  const p = feature.properties;
  if (p.layer === 'candidato_pendiente' || p.estado_verificacion === 'pendiente') {
    return 'pendiente';
  }
  return 'confirmado';
}

function buildSearchIndex(feature: SportsFeature): {
  words: Set<string>;
  rawTokens: string[];
  phrases: string[];
} {
  const p = feature.properties;
  const sports = extractFeatureSports(feature);
  const category = extractFeatureCategory(feature);
  const sede = (p.sede || '').toUpperCase();

  const phrases: string[] = [];
  const push = (val?: string | null) => {
    if (val && val.trim()) phrases.push(normalizeText(val));
  };

  push(p.nombre);
  push(p.nombre_registrado);
  push(p.codigo);
  push(p.record_id);
  push(p.osm_id);
  for (const ref of p.osm_refs || []) push(ref);
  for (const ref of p.fuentes_relacionadas || []) push(ref);
  push(p.tipo);
  push(p.tipo_nombre);
  push(p.categoria);
  push(p.categoria_nombre);
  push(CATEGORY_LABELS[category]);
  push(p.leisure);
  push(p.sport);
  push(p.material);
  push(p.operator);
  push(p.origen_datos_nombre);
  push(p.sede);
  // Intentionally use normalized SEDE_SYNONYMS rather than raw overlapping strings
  // so Campus Universitario never collides with Ciudad Universitaria.
  if (sede && SEDE_SYNONYMS[sede]) {
    for (const syn of SEDE_SYNONYMS[sede]) push(syn);
  } else {
    push(p.sede_nombre);
    push(p.boundary_ref);
  }
  for (const al of p.alias || []) push(al);

  // Add exact sport synonyms ONLY for declared sports (never infer soccer/basketball from multi)
  for (const sp of sports) {
    push(sp);
    push(SPORT_LABELS[sp]);
    for (const syn of SPORT_SYNONYMS[sp] || []) push(syn);
  }
  // Multi-sport facilities (e.g. soccer;basketball) also match "multiple" / "cancha multiple"
  if (sports.length > 1) {
    push('cancha multiple');
    push('polifuncional');
  }

  // Category & leisure synonyms (e.g. swimming_pool -> piscina, stadium -> estadio)
  for (const syn of CATEGORY_SYNONYMS[category] || []) push(syn);
  if (p.leisure && SPORT_SYNONYMS[p.leisure]) {
    for (const syn of SPORT_SYNONYMS[p.leisure]) push(syn);
  }

  // Split OSM numeric id (e.g. "way/1210825968" -> "way/1210825968", "way", "1210825968")
  const words = new Set<string>();
  const rawTokens: string[] = [];
  for (const ph of phrases) {
    rawTokens.push(ph);
    for (const tok of ph.split(/[\s,;:()—–-]+/)) {
      if (!tok) continue;
      words.add(tok);
      rawTokens.push(tok);
      if (tok.includes('/')) {
        for (const sub of tok.split('/')) {
          if (sub) {
            words.add(sub);
            rawTokens.push(sub);
          }
        }
      }
    }
  }

  return { words, rawTokens, phrases };
}

function matchesToken(
  token: string,
  index: { words: Set<string>; rawTokens: string[]; phrases: string[] }
): boolean {
  if (index.words.has(token)) return true;
  // Short tokens (1-2 chars like "cu") require whole-word match to prevent false substring hits
  if (token.length <= 2) return false;
  return index.rawTokens.some((candidate) => candidate.includes(token));
}

export function matchesQuery(feature: SportsFeature, q: string): boolean {
  const queryTokens = tokenize(q);
  if (queryTokens.length === 0) return true;
  const index = buildSearchIndex(feature);
  return queryTokens.every((tok) => matchesToken(tok, index));
}

export function filterFeatures(
  features: SportsFeature[],
  criteria: FilterCriteria
): SportsFeature[] {
  const {
    q = '',
    sede = '',
    categoria = '',
    sport = '',
    layer = '',
    status = '',
    sourceView = '',
  } = criteria;
  return features.filter((f) => {
    const p = f.properties;
    const featureLayer = p.layer || 'area';
    if (featureLayer === 'limite_candidato') return false;
    if (sourceView === 'reconciled') {
      if (
        extractFeatureStatus(f) === 'pendiente' &&
        p.reconciliado_unico === false
      ) {
        return false;
      }
    } else if (sourceView === 'osm') {
      if (extractFeatureOrigin(f) !== 'osm') return false;
    } else if (sourceView === 'digitalizacion_manual') {
      if (extractFeatureOrigin(f) !== 'digitalizacion_manual') return false;
    }
    if (layer && featureLayer !== layer) return false;
    if (status && extractFeatureStatus(f) !== status) return false;
    if (sede && (p.sede || '') !== sede) return false;
    if (categoria && extractFeatureCategory(f) !== categoria) return false;
    if (sport && !extractFeatureSports(f).includes(sport.toLowerCase())) return false;
    if (q && !matchesQuery(f, q)) return false;
    return true;
  });
}

// Backward-compatible signature kept for existing callers/tests
export function filterSports(
  features: SportsFeature[],
  q: string,
  sede: string,
  tipo: string,
  layer: LayerKind | '' = ''
): SportsFeature[] {
  return features.filter((f) => {
    const p = f.properties;
    const featureLayer = p.layer || 'area';
    if (featureLayer === 'limite_candidato') return false;
    if (layer && featureLayer !== layer) return false;
    if (sede && (p.sede || '') !== sede) return false;
    if (tipo && p.tipo !== tipo && extractFeatureCategory(f) !== tipo) return false;
    if (q && !matchesQuery(f, q)) return false;
    return true;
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
    capa_importada: [],
  };
  for (const f of features) {
    const layer = f.properties.layer || 'area';
    grouped[layer].push(f);
  }
  return grouped;
}

export type FacetOption = {
  code: string;
  label: string;
  count: number;
};

export function computeFacetOptions(
  allFacilities: SportsFeature[],
  criteria: FilterCriteria,
  sedeNames: Record<string, string> = {}
) {
  const forSede = filterFeatures(allFacilities, { ...criteria, sede: '' });
  const forCategory = filterFeatures(allFacilities, { ...criteria, categoria: '' });
  const forSport = filterFeatures(allFacilities, { ...criteria, sport: '' });

  const sedeMap = new Map<string, number>();
  for (const f of forSede) {
    if (f.properties.sede) {
      sedeMap.set(f.properties.sede, (sedeMap.get(f.properties.sede) || 0) + 1);
    }
  }
  for (const code of Object.keys(sedeNames)) {
    if (!sedeMap.has(code)) sedeMap.set(code, 0);
  }

  const catMap = new Map<string, number>();
  for (const f of forCategory) {
    const c = extractFeatureCategory(f);
    catMap.set(c, (catMap.get(c) || 0) + 1);
  }
  if (criteria.categoria && !catMap.has(criteria.categoria)) {
    catMap.set(criteria.categoria, 0);
  }

  const sportMap = new Map<string, number>();
  for (const f of forSport) {
    for (const sp of extractFeatureSports(f)) {
      sportMap.set(sp, (sportMap.get(sp) || 0) + 1);
    }
  }
  if (criteria.sport) {
    const selectedSport = criteria.sport.toLowerCase();
    if (!sportMap.has(selectedSport)) {
      sportMap.set(selectedSport, 0);
    }
  }

  const sedes: FacetOption[] = [...sedeMap.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([code, count]) => ({
      code,
      label: sedeNames[code] ? `${code} — ${sedeNames[code]}` : code,
      count,
    }));

  const categories: FacetOption[] = [...catMap.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([code, count]) => ({
      code,
      label: CATEGORY_LABELS[code] || code,
      count,
    }));

  const sports: FacetOption[] = [...sportMap.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([code, count]) => ({
      code,
      label: SPORT_LABELS[code] || code,
      count,
    }));

  return { sedes, categories, sports };
}

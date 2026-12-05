/**
 * Diccionario centralizado de equivalencias deportivas, categorías y sedes UAGRM.
 * No expande `multi` a deportes específicos ni inventa nombres institucionales.
 */

export const SPORT_LABELS: Record<string, string> = {
  soccer: 'Fútbol',
  futsal: 'Fútbol de salón',
  basketball: 'Básquet',
  volleyball: 'Voleibol',
  multi: 'Multideportivo',
  tennis: 'Tenis',
  padel: 'Pádel',
  running: 'Atletismo',
  fitness: 'Ejercicio',
  racquet: 'Raquetbol',
  swimming_pool: 'Natación',
  swimming: 'Natación',
};

export const SPORT_SYNONYMS: Record<string, readonly string[]> = {
  soccer: ['soccer', 'futbol', 'fútbol'],
  futsal: ['futsal', 'futbol sala', 'fútbol sala', 'futbol de salon', 'fútbol de salón'],
  basketball: ['basketball', 'basquet', 'básquet', 'basquetbol', 'básquetbol', 'baloncesto'],
  swimming_pool: ['swimming_pool', 'swimming', 'piscina', 'natacion', 'natación'],
  volleyball: ['volleyball', 'voleibol', 'voley', 'vóley'],
  multi: ['multi', 'multideportivo', 'polifuncional', 'cancha multiple', 'cancha múltiple'],
  stadium: ['stadium', 'estadio'],
  tennis: ['tennis', 'tenis'],
  padel: ['padel', 'pádel'],
  running: ['running', 'atletismo', 'pista de atletismo'],
  fitness: ['fitness', 'ejercicio', 'entrenamiento'],
  racquet: ['racquet', 'raquetbol', 'ráquetbol'],
};

export const CATEGORY_LABELS: Record<string, string> = {
  CANCHA: 'Cancha deportiva',
  PISCINA: 'Piscina',
  ESTADIO: 'Estadio',
  CENTRO_DEPORTIVO: 'Centro deportivo',
  PISTA: 'Pista deportiva',
  ESTACION_FITNESS: 'Estación de ejercicio',
  EDIFICIO_DEPORTIVO: 'Edificio deportivo',
  DEPORTIVO: 'Campo deportivo',
  PUNTO_INTERES: 'Acceso / Punto de interés',
  VIA: 'Sendero / Vía',
};

export const CATEGORY_SYNONYMS: Record<string, readonly string[]> = {
  CANCHA: ['cancha', 'cancha deportiva', 'pitch'],
  PISCINA: ['piscina', 'natacion', 'natación', 'swimming_pool'],
  ESTADIO: ['estadio', 'stadium'],
  CENTRO_DEPORTIVO: ['centro deportivo', 'sports_centre'],
  PISTA: ['pista', 'pista de atletismo', 'track'],
  ESTACION_FITNESS: ['estacion de ejercicio', 'fitness_station', 'ejercicio'],
  EDIFICIO_DEPORTIVO: ['edificio', 'edificio deportivo', 'coliseo', 'gimnasio'],
};

export const SEDE_SYNONYMS: Record<string, readonly string[]> = {
  CU: ['cu', 'ciudad universitaria', 'ciudadela universitaria'],
  CAMPUS: ['campus', 'campus universitario'],
  VALLECITO: ['vallecito', 'el vallecito'],
  MUSEO: ['museo'],
};

export const MATERIAL_LABELS: Record<string, string> = {
  grass: 'Césped natural',
  cesped_natural: 'Césped natural',
  artificial_turf: 'Césped sintético',
  cesped_sintetico: 'Césped sintético',
  concrete: 'Cemento',
  cemento: 'Cemento',
  asphalt: 'Pavimento',
  pavimento: 'Pavimento',
  dirt: 'Tierra',
  tierra: 'Tierra',
  clay: 'Arcilla',
  gravel: 'Ripio',
  ripio: 'Ripio',
};

export function formatMaterial(value?: string | null): string | undefined {
  if (!value) return undefined;
  const key = value.trim().toLowerCase();
  return MATERIAL_LABELS[key] || value;
}

export function formatSportLabel(sportCode: string): string {
  const key = sportCode.trim().toLowerCase();
  return SPORT_LABELS[key] || sportCode;
}

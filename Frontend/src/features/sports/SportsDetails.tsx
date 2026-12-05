import { ExternalLink } from 'lucide-react';
import type { LayerKind, SportsFeature } from './sports.types';
import {
  extractFeatureCategory,
  extractFeatureSports,
} from '../../shared/utils/filter';
import {
  CATEGORY_LABELS,
  formatMaterial,
  formatSportLabel,
} from '../../shared/utils/searchDictionary';

const LAYER_TITLES: Record<LayerKind, string> = {
  area: 'Campo deportivo confirmado',
  edificio: 'Edificio deportivo confirmado',
  punto_interes: 'Acceso o punto de interés',
  via: 'Sendero o vía',
  candidato_pendiente: 'Candidato pendiente de revisión',
  limite_candidato: 'Límite candidato OSM',
  capa_importada: 'Capa importada · solo navegador',
};

function formatImportedValue(val: unknown): string {
  if (val === null || val === undefined || String(val).trim() === '') {
    return '—';
  }
  if (typeof val === 'boolean') return val ? 'Sí' : 'No';
  return String(val);
}

function formatBool(v?: boolean | null): string {
  if (v == null) return 'No registrado';
  return v ? 'Sí' : 'No';
}

function formatNumber(val?: number | null, unit = ''): string | null {
  if (typeof val !== 'number' || !Number.isFinite(val)) return null;
  return `${val.toLocaleString('es-BO', { maximumFractionDigits: 2 })}${unit ? ` ${unit}` : ''}`;
}

export default function SportsDetails({
  feature,
  isEditingImported = false,
  onUpdateImportedAttr,
}: {
  feature: SportsFeature | null;
  isEditingImported?: boolean;
  onUpdateImportedAttr?: (
    featureId: string,
    column: string,
    value: string
  ) => void;
}) {
  if (!feature) {
    return (
      <section className="details-body">
        <h2>Explora el mapa</h2>
        <p className="dock-hint" style={{ marginTop: 6 }}>
          Selecciona una instalación, límite o candidato del mapa o de la tabla
          para consultar su ficha técnica y procedencia.
        </p>
      </section>
    );
  }

  const p = feature.properties;
  const layer = p.layer || 'area';
  const isPending =
    layer === 'candidato_pendiente' || p.estado_verificacion === 'pendiente';
  const isBoundary = layer === 'limite_candidato';
  const isImported = layer === 'capa_importada';
  const geomType = p.geom_type || feature.geometry.type;

  const sports = extractFeatureSports(feature);
  const sportsText =
    sports.length > 0
      ? sports.map(formatSportLabel).join(', ')
      : 'No registrado';
  const categoryCode = extractFeatureCategory(feature);
  const categoryText =
    p.categoria_nombre || CATEGORY_LABELS[categoryCode] || p.tipo_nombre || 'No registrado';

  const osmUrl =
    p.osm_url && p.osm_url.startsWith('https://www.openstreetmap.org/')
      ? p.osm_url
      : p.osm_id && /^(node|way|relation)\/[0-9]+$/.test(p.osm_id)
        ? `https://www.openstreetmap.org/${p.osm_id}`
        : null;

  const rows: [string, string][] = [];

  if (isPending) {
    const prelimStr =
      geomType === 'Point'
        ? 'Sin superficie (geometría puntual)'
        : geomType === 'LineString'
          ? 'Sin superficie (geometría lineal)'
          : formatNumber(p.area_m2_preliminar, 'm²')
            ? `${formatNumber(p.area_m2_preliminar, 'm²')} (${p.area_metodo || 'preliminar EPSG:32720'})`
            : 'No calculada';

    const distStr = formatNumber(p.distance_m, 'm') || 'No registrado';

    rows.push(
      ['Estado de verificación', 'Pendiente de verificación (NO oficial)'],
      ['Identificador OSM', p.osm_id || p.codigo || 'No registrado'],
      [
        'Nombre registrado',
        p.nombre_registrado || 'No registrado (etiqueta descriptiva)',
      ],
      ['Tipo de instalación', categoryText],
      ['Deportes', sportsText],
      [
        'Sede candidata',
        p.sede_nombre
          ? `${p.sede ? `${p.sede} — ` : ''}${p.sede_nombre}`
          : p.sede || 'No registrado',
      ],
      ['Relación espacial', p.spatial_rel || 'No registrado'],
      ['Distancia al recinto', distStr],
      ['Superficie preliminar', prelimStr],
      ['Material', formatMaterial(p.material) || 'No registrado'],
      ['Acceso (OSM)', p.acceso || 'Pendiente de verificación'],
      ['Operador (OSM)', p.operator || 'No registrado'],
      ['Etiqueta OSM', [p.leisure, p.sport, p.building ? `building=${p.building}` : null].filter(Boolean).join(' · ') || 'No registrado'],
      ['Procedencia', p.procedencia || 'OpenStreetMap (ODbL) — candidato sin verificar']
    );
  } else if (isBoundary) {
    rows.push(
      ['Estado', 'Límite candidato OSM (no oficial)'],
      ['Identificador OSM', p.osm_id || 'No registrado'],
      ['Nombre registrado', p.nombre_registrado || p.nombre || 'No registrado'],
      ['Código de referencia', p.codigo || 'No registrado'],
      ['Procedencia', p.procedencia || 'OpenStreetMap (ODbL)']
    );
  } else if (isImported) {
    const attrs = p.imported_attributes || {};
    rows.push(
      ['Estado', 'Temporal en navegador (no guardado en BD)'],
      ['Capa / archivo', p.imported_layer_name || 'Shapefile local'],
      ['Geometría', geomType]
    );
    const entries = Object.entries(attrs);
    if (entries.length === 0) {
      rows.push(['Atributos (.dbf)', 'Sin columnas de atributos']);
    } else {
      for (const [col, val] of entries) {
        rows.push([`Attr: ${col}`, formatImportedValue(val)]);
      }
    }
  } else {
    rows.push(
      ['Estado de verificación', 'Confirmado'],
      ['Código', p.codigo || 'No registrado'],
      ['Identificador OSM', p.osm_id || 'No registrado'],
      [
        'Sede',
        p.sede_nombre
          ? `${p.sede ? `${p.sede} — ` : ''}${p.sede_nombre}`
          : p.sede || 'No registrado',
      ],
      ['Tipo de instalación', p.tipo_nombre || categoryText],
      ['Deportes', sportsText]
    );

    if (layer === 'area') {
      rows.push(
        ['Material', formatMaterial(p.material) || 'No registrado'],
        ['Acceso', p.verificado_en ? p.acceso || 'No registrado' : 'Pendiente de verificación'],
        ['Superficie verificada', formatNumber(p.area_m2, 'm²') || 'No registrado'],
        ['Verificado', p.verificado_en || 'Pendiente de verificación'],
        ['Evidencia', p.evidencia || 'No registrado']
      );
    } else if (layer === 'edificio') {
      rows.push(
        ['Uso', p.uso || 'No registrado'],
        ['Pisos', p.pisos != null ? String(p.pisos) : 'No registrado'],
        ['Ascensor', formatBool(p.ascensor)],
        ['Superficie verificada', formatNumber(p.area_m2, 'm²') || 'No registrado'],
        ['Descripción', p.descripcion || 'No registrado']
      );
    } else if (layer === 'punto_interes') {
      rows.push(
        ['Piso', p.piso != null ? String(p.piso) : 'No registrado'],
        ['Accesible', formatBool(p.accesible)],
        ['Área de huella', formatNumber(p.area_m2, 'm²') || 'No registrado'],
        ['Nota', p.nota || 'No registrado'],
        ['Verificado', p.verificado_en || 'Pendiente de verificación']
      );
    } else if (layer === 'via') {
      rows.push(
        ['Superficie', formatMaterial(p.superficie || p.material) || 'No registrado'],
        ['Área de huella', formatNumber(p.area_m2, 'm²') || 'No registrado'],
        ['Perímetro', formatNumber(p.perimetro_m, 'm') || 'No registrado'],
        ['Longitud del eje', formatNumber(p.longitud_m, 'm') || 'No registrado'],
        ['Techado', formatBool(p.techado)],
        ['Accesible', formatBool(p.accesible)],
        ['Verificado', p.verificado_en || 'Pendiente de verificación']
      );
    }
    rows.push(['Procedencia', p.procedencia || 'Esquema propio SIG UAGRM (Grupo 18)']);
  }

  return (
    <section className="details-body" aria-label="Ficha de infraestructura">
      <div
        className={`detail-pill ${
          isPending
            ? 'pill-pending'
            : isBoundary
              ? 'pill-boundary'
              : isImported
                ? 'pill-imported'
                : 'pill-confirmed'
        }`}
      >
        {LAYER_TITLES[layer]}
      </div>
      <h2>{p.nombre || p.codigo || 'No registrado'}</h2>
      {isPending && !p.nombre_registrado && (
        <p className="caption-note">
          Etiqueta descriptiva generada a partir de atributos OSM; no constituye un
          nombre oficial universitario.
        </p>
      )}
      {isImported && isEditingImported && onUpdateImportedAttr ? (
        <div className="detail-edit-list">
          <dl className="detail-list">
            {rows.slice(0, 3).map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          {Object.entries(p.imported_attributes || {}).map(([col, val]) => (
            <label key={col} className="detail-edit-field">
              {col}
              <input
                type="text"
                value={val === null || val === undefined ? '' : String(val)}
                onChange={(e) =>
                  onUpdateImportedAttr(
                    String(feature.id || ''),
                    col,
                    e.target.value
                  )
                }
              />
            </label>
          ))}
        </div>
      ) : (
        <dl className="detail-list">
          {rows.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {osmUrl && (
        <p className="osm-link-wrap">
          <a
            href={osmUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="osm-link"
          >
            Ver objeto original en OpenStreetMap <ExternalLink size={13} />
          </a>
        </p>
      )}
      {p.fotos
        ?.filter((url) => url.startsWith('https://'))
        .map((url) => (
          <img key={url} src={url} alt="Fotografía de la instalación" />
        ))}
    </section>
  );
}

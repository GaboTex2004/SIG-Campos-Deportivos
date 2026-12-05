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
  via: 'Sendero o vía de acceso',
  candidato_pendiente: 'Registro pendiente de verificación',
  limite_candidato: 'Límite universitario referencial (OSM)',
  capa_importada: 'Capa importada · solo navegador',
};

const VALID_OSM_ID_RE = /^(node|way|relation)\/[0-9]+$/;

function formatOriginLabel(
  origin?: string | null,
  fallback?: string | null
): string {
  if (fallback) return fallback;
  switch (origin) {
    case 'digitalizacion_manual':
      return 'Digitalización manual (Google Earth Pro)';
    case 'levantamiento_campo':
      return 'Levantamiento de campo Grupo 18';
    case 'archivo_importado':
      return 'Archivo externo importado (navegador)';
    case 'institucional':
      return 'Información oficial / institucional';
    case 'osm':
      return 'OpenStreetMap (Overpass API · ODbL)';
    default:
      return 'OpenStreetMap (ODbL)';
  }
}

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
    p.categoria_nombre ||
    CATEGORY_LABELS[categoryCode] ||
    p.tipo_nombre ||
    'No registrado';

  const isManualDigitized = p.origen_datos === 'digitalizacion_manual';
  const validDirectOsmId =
    p.osm_id && VALID_OSM_ID_RE.test(p.osm_id) ? p.osm_id : null;
  // Never generate OpenStreetMap URLs for survey/... or manual codes
  const osmUrl =
    p.osm_url &&
    p.osm_url.startsWith('https://www.openstreetmap.org/') &&
    VALID_OSM_ID_RE.test(
      p.osm_url.replace('https://www.openstreetmap.org/', '')
    )
      ? p.osm_url
      : validDirectOsmId
        ? `https://www.openstreetmap.org/${validDirectOsmId}`
        : null;

  const validOsmRefs = (p.osm_refs || []).filter((ref) =>
    VALID_OSM_ID_RE.test(ref)
  );

  const rows: [string, string][] = [];

  if (isPending) {
    const prelimStr =
      geomType === 'Point'
        ? 'Sin superficie (geometría puntual)'
        : geomType === 'LineString'
          ? 'Sin superficie (geometría lineal)'
          : formatNumber(p.area_m2_preliminar, 'm²')
            ? `${formatNumber(p.area_m2_preliminar, 'm²')} (${p.area_metodo || 'WGS84 Geod preliminar'})`
            : 'No calculada';

    const distStr = formatNumber(p.distance_m, 'm') || 'No aplica';

    rows.push(
      ['Estado', 'Pendiente de verificación (NO oficial)'],
      [
        'Fuente de geometría',
        formatOriginLabel(p.origen_datos, p.origen_datos_nombre),
      ],
      ['Código canónico', p.codigo || 'No registrado']
    );

    if (p.record_id && p.record_id !== p.codigo) {
      rows.push(['Registro interno', p.record_id]);
    }
    if (validDirectOsmId) {
      rows.push(['Identificador OSM', validDirectOsmId]);
    } else if (validOsmRefs.length > 0) {
      rows.push(['Referencias OSM (auditoría)', validOsmRefs.join(', ')]);
    } else if (isManualDigitized) {
      rows.push(['Referencias OSM (auditoría)', 'Sin objeto OSM equivalente']);
    }

    rows.push(
      [
        'Nombre registrado',
        p.nombre_registrado ||
          (isManualDigitized
            ? p.nombre || 'No registrado'
            : 'No registrado (etiqueta descriptiva)'),
      ],
      ['Tipo de instalación', p.tipo_nombre || categoryText],
      ['Deportes', sportsText],
      [
        isManualDigitized ? 'Sede declarada' : 'Sede candidata',
        p.sede_nombre
          ? `${p.sede ? `${p.sede} — ` : ''}${p.sede_nombre}`
          : p.sede || 'No registrado',
      ]
    );

    if (p.entity_type) {
      rows.push(['Capa propuesta', p.entity_type]);
    }
    if (!isManualDigitized) {
      rows.push(
        ['Relación espacial', p.spatial_rel || 'No registrado'],
        ['Distancia al recinto', distStr]
      );
    }
    rows.push(
      ['Superficie preliminar', prelimStr],
      ['Material', formatMaterial(p.material) || 'No registrado'],
      [
        isManualDigitized ? 'Acceso' : 'Acceso (OSM)',
        p.acceso || 'Pendiente de verificación',
      ]
    );
    if (!isManualDigitized) {
      rows.push(
        ['Operador (OSM)', p.operator || 'No registrado'],
        [
          'Etiqueta OSM',
          [
            p.leisure,
            p.sport,
            p.building ? `building=${p.building}` : null,
          ]
            .filter(Boolean)
            .join(' · ') || 'No registrado',
        ]
      );
    }
    if (p.fuentes_relacionadas && p.fuentes_relacionadas.length > 1) {
      rows.push(['Fuentes vinculadas', p.fuentes_relacionadas.join(' · ')]);
    }
    if (p.conciliacion_motivo) {
      rows.push(['Criterio de conciliación', p.conciliacion_motivo]);
    }
    if (p.alerta_revision) {
      rows.push(['Observación de revisión', p.alerta_revision]);
    }
    if (p.nota) {
      rows.push(['Notas', p.nota]);
    }
    rows.push([
      'Procedencia',
      p.procedencia ||
        formatOriginLabel(p.origen_datos, p.origen_datos_nombre),
    ]);
  } else if (isBoundary) {
    rows.push(
      ['Estado', 'Límite universitario referencial OSM (NO oficial)'],
      ['Identificador OSM', validDirectOsmId || 'No registrado'],
      ['Nombre registrado', p.nombre_registrado || p.nombre || 'No registrado'],
      ['Código de sede', p.codigo || 'No registrado'],
      ['Procedencia', p.procedencia || 'OpenStreetMap (ODbL)']
    );
  } else if (isImported) {
    const attrs = p.imported_attributes || {};
    rows.push(
      ['Estado', 'Temporal en navegador (no guardado en BD)'],
      ['Alcance', 'Archivo externo independiente de los filtros principales'],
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
      ['Estado', 'Confirmado'],
      ['Código canónico', p.codigo || 'No registrado'],
      ['Identificador OSM', validDirectOsmId || 'No aplica'],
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
        [
          'Acceso',
          p.verificado_en
            ? p.acceso || 'No registrado'
            : 'Pendiente de verificación',
        ],
        [
          'Superficie verificada',
          formatNumber(p.area_m2, 'm²') || 'No registrado',
        ],
        ['Verificado', p.verificado_en || 'Pendiente de verificación'],
        ['Evidencia', p.evidencia || 'No registrado']
      );
    } else if (layer === 'edificio') {
      rows.push(
        ['Uso', p.uso || 'No registrado'],
        ['Pisos', p.pisos != null ? String(p.pisos) : 'No registrado'],
        ['Ascensor', formatBool(p.ascensor)],
        [
          'Superficie verificada',
          formatNumber(p.area_m2, 'm²') || 'No registrado',
        ],
        ['Descripción', p.descripcion || 'No registrado']
      );
    } else if (layer === 'punto_interes') {
      rows.push(
        ['Geometría', geomType],
        ['Piso', p.piso != null ? String(p.piso) : 'No registrado'],
        ['Accesible', formatBool(p.accesible)],
        ['Nota', p.nota || 'No registrado'],
        ['Verificado', p.verificado_en || 'Pendiente de verificación']
      );
    } else if (layer === 'via') {
      rows.push(
        ['Geometría', geomType],
        [
          'Superficie',
          formatMaterial(p.superficie || p.material) || 'No registrado',
        ],
        [
          'Longitud del eje',
          formatNumber(p.longitud_m, 'm') || 'No registrado',
        ],
        ['Techado', formatBool(p.techado)],
        ['Accesible', formatBool(p.accesible)],
        ['Verificado', p.verificado_en || 'Pendiente de verificación']
      );
    }
    rows.push([
      'Procedencia',
      p.procedencia || 'Esquema propio SIG UAGRM (Grupo 18)',
    ]);
  }

  return (
    <section className="details-body" aria-label="Ficha de infraestructura">
      <div
        className={`detail-pill ${
          isPending
            ? isManualDigitized
              ? 'pill-manual'
              : 'pill-pending'
            : isBoundary
              ? 'pill-boundary'
              : isImported
                ? 'pill-imported'
                : 'pill-confirmed'
        }`}
      >
        {isPending
          ? isManualDigitized
            ? 'Digitalización manual · pendiente'
            : 'Candidato OSM · pendiente'
          : LAYER_TITLES[layer]}
      </div>
      <h2>{p.nombre || p.codigo || 'No registrado'}</h2>
      {isPending && !isManualDigitized && !p.nombre_registrado && (
        <p className="caption-note">
          Etiqueta descriptiva generada a partir de atributos OSM; no constituye
          un nombre oficial universitario.
        </p>
      )}
      {isPending && isManualDigitized && (
        <p className="caption-note caption-note--manual">
          Geometría digitalizada manualmente en Google Earth Pro por Grupo 18;
          requiere evidencia de campo y revisión de redistribución antes de
          publicarse.
        </p>
      )}
      {isImported && isEditingImported && onUpdateImportedAttr ? (
        <div className="detail-edit-list">
          <dl className="detail-list">
            {rows.slice(0, 4).map(([label, value]) => (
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
      {!osmUrl && validOsmRefs.length > 0 && (
        <div className="osm-link-wrap">
          {validOsmRefs.map((ref) => (
            <p key={ref} style={{ margin: '4px 0' }}>
              <a
                href={`https://www.openstreetmap.org/${ref}`}
                target="_blank"
                rel="noopener noreferrer"
                className="osm-link"
              >
                Referencia OSM ({ref}) <ExternalLink size={13} />
              </a>
            </p>
          ))}
        </div>
      )}
      {p.fotos
        ?.filter((url) => url.startsWith('https://'))
        .map((url) => (
          <img key={url} src={url} alt="Fotografía de la instalación" />
        ))}
    </section>
  );
}

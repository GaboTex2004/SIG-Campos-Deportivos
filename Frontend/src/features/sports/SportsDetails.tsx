import type { LayerKind, SportsFeature } from './sports.types';

const LAYER_TITLES: Record<LayerKind, string> = {
  area: 'CAMPO DEPORTIVO CONFIRMADO',
  edificio: 'EDIFICIO DEPORTIVO CONFIRMADO',
  punto_interes: 'ACCESO / PUNTO DE INTERÉS',
  via: 'SENDERO / VÍA DE ACCESO',
  candidato_pendiente: 'CANDIDATO PENDIENTE DE REVISIÓN (LOCAL)',
  limite_candidato: 'LÍMITE UNIVERSITARIO CANDIDATO (OSM)',
};

function formatBool(v?: boolean) {
  if (v == null) return undefined;
  return v ? 'Sí' : 'No';
}

export default function SportsDetails({
  feature,
}: {
  feature: SportsFeature | null;
}) {
  if (!feature) {
    return (
      <section>
        <h2>Explora el mapa</h2>
        <p>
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

  const rows: [string, string | undefined][] = [
    ['Estado', isPending ? 'Pendiente de verificación (NO oficial)' : isBoundary ? 'Límite candidato (no oficial)' : 'Confirmado'],
    ['Código / ID', p.codigo],
    ['Identificador OSM', p.osm_id],
    ['Procedencia', p.procedencia],
    ['Sede / Recinto', p.sede_nombre ? `${p.sede || ''} — ${p.sede_nombre}`.replace(/^ — /, '') : p.sede],
    ['Tipo', p.tipo_nombre || p.tipo],
  ];

  if (layer === 'candidato_pendiente') {
    rows.push(
      ['Relación espacial', p.spatial_rel],
      [
        'Distancia al límite',
        p.distance_m != null ? `${p.distance_m.toLocaleString('es-BO')} m` : undefined,
      ],
      ['Límite candidato', p.boundary_ref],
      ['Etiqueta OSM leisure', p.leisure],
      ['Etiqueta OSM sport', p.sport],
      ['Operador OSM', p.operator],
      ['Fuente OSM', p.source]
    );
  } else if (layer === 'limite_candidato') {
    rows.push([
      'Extensión (bbox)',
      p.bbox ? p.bbox.join(', ') : undefined,
    ]);
  } else if (layer === 'area') {
    rows.push(
      ['Material', p.material],
      ['Acceso', p.verificado_en ? p.acceso : 'Pendiente de verificación'],
      [
        'Superficie',
        p.area_m2 != null ? `${p.area_m2.toLocaleString('es-BO')} m²` : undefined,
      ],
      ['Verificado', p.verificado_en],
      ['Evidencia', p.evidencia]
    );
  } else if (layer === 'edificio') {
    rows.push(
      ['Uso', p.uso],
      ['Pisos', p.pisos != null ? String(p.pisos) : undefined],
      ['Ascensor', formatBool(p.ascensor)],
      [
        'Superficie',
        p.area_m2 != null ? `${p.area_m2.toLocaleString('es-BO')} m²` : undefined,
      ],
      ['Descripción', p.descripcion]
    );
  } else if (layer === 'punto_interes') {
    rows.push(
      ['Piso', p.piso != null ? String(p.piso) : undefined],
      ['Accesible', formatBool(p.accesible)],
      ['Nota', p.nota],
      ['Verificado', p.verificado_en]
    );
  } else if (layer === 'via') {
    rows.push(
      ['Superficie', p.superficie || p.material],
      ['Techado', formatBool(p.techado)],
      ['Accesible', formatBool(p.accesible)],
      [
        'Longitud',
        p.longitud_m != null
          ? `${p.longitud_m.toLocaleString('es-BO')} m`
          : undefined,
      ],
      ['Verificado', p.verificado_en]
    );
  }

  return (
    <section aria-label="Ficha de infraestructura">
      <div className={`detail-pill ${isPending ? 'pill-pending' : isBoundary ? 'pill-boundary' : 'pill-confirmed'}`}>
        {LAYER_TITLES[layer]}
      </div>
      <h2>{p.nombre || p.codigo || 'No registrado'}</h2>
      <dl>
        {rows
          .filter(([, value]) => value !== undefined && value !== '')
          .map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
      </dl>
      {p.fotos
        ?.filter((url) => url.startsWith('https://'))
        .map((url) => (
          <img key={url} src={url} alt="Fotografía de la instalación" />
        ))}
    </section>
  );
}

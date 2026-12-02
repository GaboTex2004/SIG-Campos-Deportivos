import type { LayerKind, SportsFeature } from './sports.types';

const LAYER_TITLES: Record<LayerKind, string> = {
  area: 'CAMPO DEPORTIVO',
  edificio: 'EDIFICIO DEPORTIVO',
  punto_interes: 'ACCESO / PUNTO DE INTERÉS',
  via: 'SENDERO / VÍA DE ACCESO',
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
          Selecciona una instalación del mapa o de la tabla para consultar su
          ficha técnica y centrar su ubicación.
        </p>
      </section>
    );
  }

  const p = feature.properties;
  const layer = p.layer || 'area';

  const rows: [string, string | undefined][] = [
    ['Código', p.codigo],
    ['Sede', p.sede_nombre ? `${p.sede} — ${p.sede_nombre}` : p.sede],
    ['Tipo', p.tipo_nombre || p.tipo],
  ];

  if (layer === 'area') {
    rows.push(
      ['Material', p.material],
      ['Acceso', p.verificado_en ? p.acceso : 'Pendiente de verificación'],
      [
        'Superficie',
        p.area_m2 != null ? `${p.area_m2.toLocaleString('es-BO')} m²` : undefined,
      ],
      ['Verificado', p.verificado_en]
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
      <small>{LAYER_TITLES[layer]}</small>
      <h2>{p.nombre || p.codigo || 'No registrado'}</h2>
      <dl>
        {rows.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value || 'No registrado'}</dd>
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

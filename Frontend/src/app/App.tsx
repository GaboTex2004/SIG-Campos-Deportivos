import { useEffect, useMemo, useState } from 'react';
import { Compass, MapPinned, RefreshCw } from 'lucide-react';
import MapView from '../features/map/MapView';
import MapLegend from '../features/map/MapLegend';
import SportsDetails from '../features/sports/SportsDetails';
import SportsTable from '../features/sports/SportsTable';
import SearchBar from '../features/search/SearchBar';
import FilterPanel from '../features/search/FilterPanel';
import { fetchMapBundle } from '../features/sports/sports.api';
import type {
  LayerKind,
  LegendItem,
  SedeItem,
  SportsFeature,
} from '../features/sports/sports.types';
import { filterSports, groupByLayer } from '../shared/utils/filter';
import { ApiError } from '../shared/api/client';
import { STATUS_MESSAGES } from '../features/map/mapConfig';

function tagLayer(features: SportsFeature[], layer: LayerKind): SportsFeature[] {
  return features.map((f) => ({
    ...f,
    properties: { ...f.properties, layer: f.properties.layer || layer },
  }));
}

export default function App() {
  const [all, setAll] = useState<SportsFeature[]>([]);
  const [boundaries, setBoundaries] = useState<SportsFeature[]>([]);
  const [sedesCatalog, setSedesCatalog] = useState<SedeItem[]>([]);
  const [legendItems, setLegendItems] = useState<LegendItem[]>([]);
  const [mode, setMode] = useState<'postgis' | 'local_geojson'>('postgis');
  const [modeWarning, setModeWarning] = useState<string | null>(null);
  const [state, setState] = useState('loading');
  const [retry, setRetry] = useState(0);
  const [q, setQ] = useState('');
  const [layer, setLayer] = useState<LayerKind | ''>('');
  const [sede, setSede] = useState('');
  const [tipo, setTipo] = useState('');
  const [selected, setSelected] = useState<SportsFeature | null>(null);
  const [focusBbox, setFocusBbox] = useState<[number, number, number, number] | null>(null);
  const [focusTick, setFocusTick] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState('loading');
    fetchMapBundle(controller.signal)
      .then((bundle) => {
        const isLocal = bundle.mode === 'local_geojson';
        const merged = [
          ...tagLayer(bundle.layers.areas?.features || [], 'area'),
          ...tagLayer(bundle.layers.edificios?.features || [], 'edificio'),
          ...tagLayer(
            bundle.layers.puntos_interes?.features || [],
            'punto_interes'
          ),
          ...tagLayer(bundle.layers.vias?.features || [], 'via'),
          ...(isLocal
            ? tagLayer(
                bundle.layers.candidatos_pendientes?.features || [],
                'candidato_pendiente'
              )
            : []),
        ];
        setAll(merged);
        setBoundaries(
          isLocal
            ? tagLayer(
                bundle.layers.limites_candidatos?.features || [],
                'limite_candidato'
              )
            : []
        );
        setSedesCatalog(bundle.sedes || []);
        setLegendItems(bundle.leyenda || []);
        setMode(isLocal ? 'local_geojson' : 'postgis');
        setModeWarning(bundle.warning || null);
        setState('ready');
      })
      .catch((e) => {
        if (e.name !== 'AbortError') {
          setState(e instanceof ApiError ? e.code : 'NETWORK_ERROR');
        }
      });
    return () => controller.abort();
  }, [retry]);

  const isLocalMode = mode === 'local_geojson';

  const features = useMemo(
    () => filterSports(all, q, sede, tipo, layer),
    [all, q, sede, tipo, layer]
  );

  const groupedLayers = useMemo(() => groupByLayer(features), [features]);

  const confirmedFeatures = useMemo(
    () =>
      features.filter(
        (f) =>
          f.properties.layer !== 'candidato_pendiente' &&
          f.properties.layer !== 'limite_candidato'
      ),
    [features]
  );

  const confirmedCount = confirmedFeatures.length;
  const pendingCount = groupedLayers.candidato_pendiente.length;

  useEffect(() => {
    if (
      selected &&
      selected.properties.layer !== 'limite_candidato' &&
      !features.some(
        (f) =>
          f.properties.codigo === selected.properties.codigo &&
          f.properties.layer === selected.properties.layer
      )
    ) {
      setSelected(null);
    }
  }, [features, selected]);

  const sedeOptions = useMemo(() => {
    if (sedesCatalog.length > 0) {
      return sedesCatalog.map((s) => ({ codigo: s.codigo, nombre: s.nombre }));
    }
    const map = new Map<string, string | undefined>();
    for (const f of all) {
      if (f.properties.sede) {
        map.set(f.properties.sede, f.properties.sede_nombre);
      }
    }
    return [...map.entries()].map(([codigo, nombre]) => ({ codigo, nombre }));
  }, [all, sedesCatalog]);

  const tipoOptions = useMemo(() => {
    const map = new Map<string, string | undefined>();
    for (const f of all) {
      if (f.properties.tipo) {
        map.set(f.properties.tipo, f.properties.tipo_nombre);
      }
    }
    return [...map.entries()].map(([codigo, nombre]) => ({ codigo, nombre }));
  }, [all]);

  const sedesWithBbox = useMemo(
    () => sedesCatalog.filter((s): s is SedeItem & { bbox: [number, number, number, number] } => Boolean(s.bbox)),
    [sedesCatalog]
  );

  const centerOnBbox = (bbox: [number, number, number, number]) => {
    setSelected(null);
    setFocusBbox(bbox);
    setFocusTick((t) => t + 1);
  };

  const centerOnAllSedes = () => {
    if (!sedesWithBbox.length) return;
    const west = Math.min(...sedesWithBbox.map((s) => s.bbox[0]));
    const south = Math.min(...sedesWithBbox.map((s) => s.bbox[1]));
    const east = Math.max(...sedesWithBbox.map((s) => s.bbox[2]));
    const north = Math.max(...sedesWithBbox.map((s) => s.bbox[3]));
    centerOnBbox([west, south, east, north]);
  };

  const statusText =
    state === 'loading'
      ? 'Cargando capas de infraestructura…'
      : state !== 'ready'
        ? STATUS_MESSAGES[state] || STATUS_MESSAGES.SERVER_ERROR
        : isLocalMode
          ? confirmedCount === 0
            ? '0 instalaciones confirmadas. Activa la capa «Candidatos deportivos pendientes» en el control de capas del mapa (arriba derecha) o selecciona una fila de la tabla para inspeccionar candidatos OSM.'
            : `${confirmedCount} instalaciones confirmadas y ${pendingCount} candidatos pendientes en revisión.`
          : !all.length
            ? 'Sin instalaciones verificadas publicadas. El inventario está en preparación.'
            : !features.length
              ? 'Sin resultados para estos filtros.'
              : `Capas verificadas: ${groupedLayers.area.length} campos · ${groupedLayers.edificio.length} edificios · ${groupedLayers.punto_interes.length} accesos/puntos · ${groupedLayers.via.length} senderos`;

  return (
    <>
      <header>
        <MapPinned size={32} />
        <div>
          <h1>
            SIG Deportivo <strong>UAGRM</strong>
          </h1>
          <p>Grupo 18 — Campos deportivos</p>
        </div>
        <span className="badge">
          {isLocalMode
            ? 'MODO LOCAL (GEOJSON) · INF442-SA'
            : 'PROYECTO ACADÉMICO · INF442-SA'}
        </span>
      </header>
      {isLocalMode && (
        <div role="note" className="local-mode-banner">
          <strong>MODO DE TRABAJO LOCAL (GeoJSON)</strong> —{' '}
          {modeWarning ||
            'Visualización local con límites y candidatos OSM pendientes de verificación. No constituye publicación oficial UAGRM.'}
        </div>
      )}
      <main>
        <aside>
          <details open>
            <summary>Buscar y explorar</summary>
            <p>
              {isLocalMode
                ? 'Explora instalaciones confirmadas y candidatos OSM en revisión diferenciados por estado.'
                : 'Consulta campos deportivos, coliseos, accesos y senderos universitarios verificados.'}
            </p>
            <SearchBar value={q} onChange={setQ} />
            <FilterPanel
              layer={layer}
              sede={sede}
              tipo={tipo}
              isLocalMode={isLocalMode}
              sedes={sedeOptions}
              tipos={tipoOptions}
              onLayer={setLayer}
              onSede={setSede}
              onTipo={setTipo}
              onClear={() => {
                setQ('');
                setLayer('');
                setSede('');
                setTipo('');
              }}
            />
          </details>
          <SportsDetails feature={selected} />
          <p className="note">
            Inventario en preparación. No se publican candidatos sin verificar
            su pertenencia a la UAGRM.
          </p>
        </aside>
        <div className="content">
          <div className="map-heading">
            <h2>Mapa de infraestructura</h2>
            <div className="counters" aria-label="Contadores de instalaciones">
              <span className="counter counter-confirmed">
                Confirmados: <strong>{confirmedCount}</strong>
              </span>
              {isLocalMode && (
                <>
                  <span className="counter counter-pending">
                    Candidatos pendientes: <strong>{pendingCount}</strong>
                  </span>
                  <span className="counter counter-boundary">
                    Límites candidatos: <strong>{boundaries.length}</strong>
                  </span>
                </>
              )}
            </div>
          </div>
          {sedesWithBbox.length > 0 && (
            <div className="sede-bar" aria-label="Centrar en sedes universitarias">
              <span className="sede-bar-label">
                <Compass size={14} /> Centrar en sede:
              </span>
              {sedesWithBbox.map((s) => (
                <button
                  key={s.codigo}
                  type="button"
                  onClick={() => centerOnBbox(s.bbox)}
                  title={s.nombre}
                >
                  {s.codigo}
                </button>
              ))}
              <button type="button" onClick={centerOnAllSedes}>
                Ver todas
              </button>
            </div>
          )}
          <div role="status" className="status">
            <span>{statusText}</span>
            {state !== 'loading' && state !== 'ready' && (
              <button type="button" onClick={() => setRetry((r) => r + 1)}>
                <RefreshCw size={14} /> Reintentar
              </button>
            )}
          </div>
          <MapView
            layers={groupedLayers}
            boundaries={boundaries}
            confirmedFeatures={confirmedFeatures}
            isLocalMode={isLocalMode}
            selected={selected}
            focusBbox={focusBbox}
            focusTick={focusTick}
            onSelect={setSelected}
          />
          <MapLegend items={legendItems} />
          <SportsTable
            features={features}
            selected={selected}
            onSelect={setSelected}
          />
        </div>
      </main>
      <footer>
        Universidad Autónoma Gabriel René Moreno · Trabajo universitario, no
        aplicación institucional oficial.
      </footer>
    </>
  );
}

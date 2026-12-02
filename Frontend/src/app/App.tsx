import { useEffect, useMemo, useState } from 'react';
import { MapPinned, RefreshCw } from 'lucide-react';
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
  const [sedesCatalog, setSedesCatalog] = useState<SedeItem[]>([]);
  const [legendItems, setLegendItems] = useState<LegendItem[]>([]);
  const [state, setState] = useState('loading');
  const [retry, setRetry] = useState(0);
  const [q, setQ] = useState('');
  const [layer, setLayer] = useState<LayerKind | ''>('');
  const [sede, setSede] = useState('');
  const [tipo, setTipo] = useState('');
  const [selected, setSelected] = useState<SportsFeature | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setState('loading');
    fetchMapBundle(controller.signal)
      .then((bundle) => {
        const merged = [
          ...tagLayer(bundle.layers.areas?.features || [], 'area'),
          ...tagLayer(bundle.layers.edificios?.features || [], 'edificio'),
          ...tagLayer(
            bundle.layers.puntos_interes?.features || [],
            'punto_interes'
          ),
          ...tagLayer(bundle.layers.vias?.features || [], 'via'),
        ];
        setAll(merged);
        setSedesCatalog(bundle.sedes || []);
        setLegendItems(bundle.leyenda || []);
        setState('ready');
      })
      .catch((e) => {
        if (e.name !== 'AbortError') {
          setState(e instanceof ApiError ? e.code : 'NETWORK_ERROR');
        }
      });
    return () => controller.abort();
  }, [retry]);

  const features = useMemo(
    () => filterSports(all, q, sede, tipo, layer),
    [all, q, sede, tipo, layer]
  );

  const groupedLayers = useMemo(() => groupByLayer(features), [features]);

  useEffect(() => {
    if (
      selected &&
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

  const statusText =
    state === 'loading'
      ? 'Cargando capas de infraestructura…'
      : state !== 'ready'
        ? STATUS_MESSAGES[state] || STATUS_MESSAGES.SERVER_ERROR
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
        <span className="badge">PROYECTO ACADÉMICO · INF442-SA</span>
      </header>
      <main>
        <aside>
          <details open>
            <summary>Buscar y explorar</summary>
            <p>
              Consulta campos deportivos, coliseos, accesos y senderos
              universitarios verificados.
            </p>
            <SearchBar value={q} onChange={setQ} />
            <FilterPanel
              layer={layer}
              sede={sede}
              tipo={tipo}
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
            <span>{features.length} resultados</span>
          </div>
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
            allFeatures={features}
            selected={selected}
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

import { useEffect, useMemo, useRef, useState } from 'react';
import { Compass, Eye, EyeOff, MapPinned, RefreshCw } from 'lucide-react';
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
import {
  computeFacetOptions,
  extractFeatureStatus,
  featureKey,
  filterFeatures,
  groupByLayer,
  type FilterCriteria,
} from '../shared/utils/filter';
import { ApiError } from '../shared/api/client';
import {
  STATUS_MESSAGES,
  type ViewportCommand,
  type ViewportCommandPayload,
} from '../features/map/mapConfig';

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

  // Filters
  const [q, setQ] = useState('');
  const [layer, setLayer] = useState<LayerKind | ''>('');
  const [statusFilter, setStatusFilter] = useState<'' | 'confirmado' | 'pendiente'>('');
  const [sede, setSede] = useState('');
  const [categoria, setCategoria] = useState('');
  const [sport, setSport] = useState('');
  const [filterNotice, setFilterNotice] = useState<string | null>(null);

  // Layer visibility in local mode: pending candidates are OFF by default
  const [showPendingLayer, setShowPendingLayer] = useState(false);
  const [pendingManuallyHidden, setPendingManuallyHidden] = useState(false);
  const [showBoundariesLayer, setShowBoundariesLayer] = useState(true);

  // Selection & unified viewport command (no competing zoom effects)
  const [selected, setSelected] = useState<SportsFeature | null>(null);
  const seqRef = useRef(1);
  const [viewportCommand, setViewportCommand] = useState<ViewportCommand | null>(null);

  const issueViewport = (cmd: ViewportCommandPayload) => {
    seqRef.current += 1;
    setViewportCommand({ ...cmd, seq: seqRef.current });
  };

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
        const loadedBoundaries = isLocal
          ? tagLayer(
              bundle.layers.limites_candidatos?.features || [],
              'limite_candidato'
            )
          : [];
        setAll(merged);
        setBoundaries(loadedBoundaries);
        setSedesCatalog(bundle.sedes || []);
        setLegendItems(bundle.leyenda || []);
        setMode(isLocal ? 'local_geojson' : 'postgis');
        setModeWarning(bundle.warning || null);
        setState('ready');
        // Initial single viewport framing on confirmed features or boundaries
        const confirmedInit = merged.filter((f) => extractFeatureStatus(f) === 'confirmado');
        issueViewport({
          kind: 'filtered',
          features: confirmedInit,
          boundaries: loadedBoundaries,
        });
      })
      .catch((e) => {
        if (e.name !== 'AbortError') {
          setState(e instanceof ApiError ? e.code : 'NETWORK_ERROR');
        }
      });
    return () => controller.abort();
  }, [retry]);

  const isLocalMode = mode === 'local_geojson';
  const hasActiveFilters = Boolean(
    q.trim() || layer || statusFilter || sede || categoria || sport
  );

  const criteria: FilterCriteria = useMemo(
    () => ({ q, sede, categoria, sport, layer, status: statusFilter }),
    [q, sede, categoria, sport, layer, statusFilter]
  );

  const features = useMemo(
    () => filterFeatures(all, criteria),
    [all, criteria]
  );

  const groupedLayers = useMemo(() => groupByLayer(features), [features]);

  const sedeNames = useMemo(() => {
    const map: Record<string, string> = {};
    for (const s of sedesCatalog) map[s.codigo] = s.nombre;
    return map;
  }, [sedesCatalog]);

  const facets = useMemo(
    () => computeFacetOptions(all, criteria, sedeNames),
    [all, criteria, sedeNames]
  );

  // Explicit incompatible filter handling (e.g. selecting Piscina while Fútbol was active)
  useEffect(() => {
    const resets: string[] = [];
    if (sport && !facets.sports.some((o) => o.code === sport && o.count > 0)) {
      setSport('');
      resets.push('Deporte');
    }
    if (
      categoria &&
      !facets.categories.some((o) => o.code === categoria && o.count > 0)
    ) {
      setCategoria('');
      resets.push('Categoría');
    }
    if (resets.length > 0) {
      setFilterNotice(
        `Se ajustó automáticamente ${resets.join(' y ')} por incompatibilidad con los demás filtros activos.`
      );
    }
  }, [facets, sport, categoria]);

  // Clear selection only if it was filtered out (boundaries stay inspectable)
  useEffect(() => {
    if (
      selected &&
      selected.properties.layer !== 'limite_candidato' &&
      !features.some((f) => featureKey(f) === featureKey(selected))
    ) {
      setSelected(null);
    }
  }, [features, selected]);

  // When an active search/filter matches pending candidates in local mode, auto-reveal the layer
  // unless the user manually hid it, and fit the viewport to the filtered results.
  const prevFilterSig = useRef('');
  useEffect(() => {
    const sig = JSON.stringify(criteria);
    if (sig === prevFilterSig.current) return;
    prevFilterSig.current = sig;

    if (!hasActiveFilters) return;
    if (
      isLocalMode &&
      groupedLayers.candidato_pendiente.length > 0 &&
      !pendingManuallyHidden
    ) {
      setShowPendingLayer(true);
    }
    if (features.length > 0) {
      issueViewport({
        kind: 'filtered',
        features,
        boundaries,
      });
    }
  }, [
    criteria,
    hasActiveFilters,
    isLocalMode,
    groupedLayers.candidato_pendiente.length,
    pendingManuallyHidden,
    features,
    boundaries,
  ]);

  const totalConfirmed = useMemo(
    () => all.filter((f) => extractFeatureStatus(f) === 'confirmado').length,
    [all]
  );
  const totalPending = useMemo(
    () => all.filter((f) => extractFeatureStatus(f) === 'pendiente').length,
    [all]
  );
  const confirmedFilteredCount =
    groupedLayers.area.length +
    groupedLayers.edificio.length +
    groupedLayers.punto_interes.length +
    groupedLayers.via.length;
  const pendingFilteredCount = groupedLayers.candidato_pendiente.length;

  const sedesWithBbox = useMemo(
    () =>
      sedesCatalog.filter(
        (s): s is SedeItem & { bbox: [number, number, number, number] } =>
          Boolean(s.bbox)
      ),
    [sedesCatalog]
  );

  const handleSelectFeature = (feature: SportsFeature) => {
    setSelected(feature);
    issueViewport({ kind: 'selected', feature });
  };

  const handleCenterSede = (bbox: [number, number, number, number]) => {
    setSelected(null);
    issueViewport({ kind: 'sede', bbox });
  };

  const handleCenterAllSedes = () => {
    if (!sedesWithBbox.length) return;
    setSelected(null);
    issueViewport({
      kind: 'all_sedes',
      bboxes: sedesWithBbox.map((s) => s.bbox),
    });
  };

  const handleTogglePendingLayer = () => {
    setShowPendingLayer((prev) => {
      const next = !prev;
      setPendingManuallyHidden(!next);
      return next;
    });
  };

  const handleClearFilters = () => {
    setQ('');
    setLayer('');
    setStatusFilter('');
    setSede('');
    setCategoria('');
    setSport('');
    setFilterNotice(null);
    setSelected(null);
    setShowPendingLayer(false);
    setPendingManuallyHidden(false);
    if (sedesWithBbox.length > 0) {
      issueViewport({
        kind: 'all_sedes',
        bboxes: sedesWithBbox.map((s) => s.bbox),
      });
    } else {
      issueViewport({ kind: 'filtered', features: all, boundaries });
    }
  };

  const hiddenMatchWarning =
    isLocalMode && !showPendingLayer && pendingFilteredCount > 0;

  const statusText =
    state === 'loading'
      ? 'Cargando capas de infraestructura…'
      : state !== 'ready'
        ? STATUS_MESSAGES[state] || STATUS_MESSAGES.SERVER_ERROR
        : features.length === 0
          ? hasActiveFilters
            ? 'Sin resultados para los filtros actuales.'
            : 'Sin instalaciones verificadas publicadas. El inventario está en preparación.'
          : isLocalMode
            ? `Mostrando ${features.length} de ${all.length} registros (${confirmedFilteredCount} confirmados · ${pendingFilteredCount} candidatos pendientes).`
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
                ? 'Explora instalaciones confirmadas y candidatos OSM diferenciados por estado.'
                : 'Consulta campos deportivos, coliseos, accesos y senderos universitarios verificados.'}
            </p>
            <SearchBar
              value={q}
              onChange={(val) => {
                setFilterNotice(null);
                setQ(val);
              }}
            />
            <FilterPanel
              layer={layer}
              status={statusFilter}
              sede={sede}
              categoria={categoria}
              sport={sport}
              isLocalMode={isLocalMode}
              sedes={facets.sedes}
              categories={facets.categories}
              sports={facets.sports}
              notice={filterNotice}
              onLayer={(val) => {
                setFilterNotice(null);
                setLayer(val);
              }}
              onStatus={(val) => {
                setFilterNotice(null);
                setStatusFilter(val);
              }}
              onSede={(val) => {
                setFilterNotice(null);
                setSede(val);
              }}
              onCategoria={(val) => {
                setFilterNotice(null);
                setCategoria(val);
              }}
              onSport={(val) => {
                setFilterNotice(null);
                setSport(val);
              }}
              onClear={handleClearFilters}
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
              <span className="counter counter-total">
                Filtrados: <strong>{features.length}</strong> / {all.length}
              </span>
              <span className="counter counter-confirmed">
                Confirmados: <strong>{confirmedFilteredCount}</strong>
                {totalConfirmed !== confirmedFilteredCount ? ` / ${totalConfirmed}` : ''}
              </span>
              {isLocalMode && (
                <>
                  <span className="counter counter-pending">
                    Candidatos pendientes: <strong>{pendingFilteredCount}</strong>
                    {totalPending !== pendingFilteredCount ? ` / ${totalPending}` : ''}
                  </span>
                  <span className="counter counter-boundary">
                    Límites OSM (ref.): <strong>{boundaries.length}</strong>
                  </span>
                </>
              )}
            </div>
          </div>

          <div className="toolbar-row">
            {sedesWithBbox.length > 0 && (
              <div className="sede-bar" aria-label="Centrar en sedes universitarias">
                <span className="sede-bar-label">
                  <Compass size={14} /> Sedes:
                </span>
                {sedesWithBbox.map((s) => (
                  <button
                    key={s.codigo}
                    type="button"
                    onClick={() => handleCenterSede(s.bbox)}
                    title={s.nombre}
                  >
                    {s.codigo}
                  </button>
                ))}
                <button type="button" onClick={handleCenterAllSedes}>
                  Ver todas
                </button>
              </div>
            )}

            {isLocalMode && (
              <div className="layer-toggles" aria-label="Capas de trabajo local">
                <button
                  type="button"
                  className={showPendingLayer ? 'btn-active-pending' : undefined}
                  onClick={handleTogglePendingLayer}
                >
                  {showPendingLayer ? <Eye size={14} /> : <EyeOff size={14} />}
                  Candidatos pendientes ({pendingFilteredCount})
                </button>
                <button
                  type="button"
                  className={showBoundariesLayer ? 'btn-active-boundary' : undefined}
                  onClick={() => setShowBoundariesLayer((v) => !v)}
                >
                  {showBoundariesLayer ? <Eye size={14} /> : <EyeOff size={14} />}
                  Límites OSM ({boundaries.length})
                </button>
              </div>
            )}
          </div>

          <div role="status" className="status">
            <span>{statusText}</span>
            {state !== 'loading' && state !== 'ready' && (
              <button type="button" onClick={() => setRetry((r) => r + 1)}>
                <RefreshCw size={14} /> Reintentar
              </button>
            )}
          </div>

          {hiddenMatchWarning && (
            <div role="note" className="layer-hidden-banner">
              <span>
                {hasActiveFilters
                  ? `Hay ${pendingFilteredCount} candidatos que coinciden con tu búsqueda, pero la capa de candidatos está oculta.`
                  : `Capa de trabajo de candidatos (${pendingFilteredCount}) deshabilitada por defecto.`}
              </span>
              <button
                type="button"
                onClick={() => {
                  setPendingManuallyHidden(false);
                  setShowPendingLayer(true);
                }}
              >
                <Eye size={14} /> Mostrar en mapa
              </button>
            </div>
          )}

          <MapView
            layers={groupedLayers}
            boundaries={boundaries}
            isLocalMode={isLocalMode}
            showPendingLayer={showPendingLayer}
            showBoundariesLayer={showBoundariesLayer}
            selected={selected}
            viewportCommand={viewportCommand}
            onSelect={handleSelectFeature}
          />
          <MapLegend items={legendItems} />
          <SportsTable
            features={features}
            totalCount={all.length}
            selected={selected}
            onSelect={handleSelectFeature}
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

import { useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronRight,
  ChevronUp,
  Compass,
  Eye,
  EyeOff,
  FileUp,
  MapPinned,
  Radar,
  RefreshCw,
  X,
} from 'lucide-react';
import MapView from '../features/map/MapView';
import MapLegend from '../features/map/MapLegend';
import SportsDetails from '../features/sports/SportsDetails';
import AttributesSheet from '../features/sports/AttributesSheet';
import SearchBar from '../features/search/SearchBar';
import FilterPanel from '../features/search/FilterPanel';
import { fetchMapBundle } from '../features/sports/sports.api';
import {
  addImportedColumn,
  removeImportedFeature,
  updateImportedFeatureAttr,
  type ImportedShapefileResult,
} from '../shared/utils/shapefileImport';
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
  DEFAULT_LEGEND,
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

  // Client-only imported Shapefile layer (never persisted to backend/DB)
  const [importedLayer, setImportedLayer] =
    useState<ImportedShapefileResult | null>(null);
  const [showImportedLayer, setShowImportedLayer] = useState(true);
  const [showImportedLabels, setShowImportedLabels] = useState(false);
  const [isEditingImported, setIsEditingImported] = useState(false);

  // Selection & unified viewport command (no competing zoom effects)
  const [selected, setSelected] = useState<SportsFeature | null>(null);
  const seqRef = useRef(1);
  const [viewportCommand, setViewportCommand] = useState<ViewportCommand | null>(null);

  // Floating interface chrome (map-first layout)
  const [dockOpen, setDockOpen] = useState(
    () => typeof window === 'undefined' || window.innerWidth > 900
  );
  const [sheetOpen, setSheetOpen] = useState(false);
  const [sheetTab, setSheetTab] = useState<'data' | 'local'>('data');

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

  // Clear selection only if it was filtered out (boundaries and imported layers stay inspectable)
  useEffect(() => {
    if (
      selected &&
      selected.properties.layer !== 'limite_candidato' &&
      selected.properties.layer !== 'capa_importada' &&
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

  const activeSelected = useMemo(() => {
    if (!selected) return null;
    if (selected.properties.layer === 'capa_importada' && importedLayer) {
      return (
        importedLayer.features.find(
          (f) => featureKey(f) === featureKey(selected)
        ) || null
      );
    }
    return selected;
  }, [selected, importedLayer]);

  const handleSelectFeature = (feature: SportsFeature) => {
    setSelected(feature);
    issueViewport({ kind: 'selected', feature });
    if (typeof window !== 'undefined' && window.innerWidth <= 900) {
      setDockOpen(false);
      setSheetOpen(false);
    }
  };

  const handleToggleSheet = () => {
    const next = !sheetOpen;
    setSheetOpen(next);
    if (next) setDockOpen(false);
  };

  const openLocalData = () => {
    setSheetTab('local');
    setSheetOpen(true);
    setDockOpen(false);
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

  const handleImportShapefile = (result: ImportedShapefileResult) => {
    setImportedLayer(result);
    setShowImportedLayer(true);
    setIsEditingImported(false);
    setSelected(null);
    issueViewport({
      kind: 'filtered',
      features: result.features,
      boundaries: [],
    });
  };

  const handleUpdateImportedAttr = (
    featureId: string,
    column: string,
    value: string
  ) => {
    setImportedLayer((prev) =>
      prev ? updateImportedFeatureAttr(prev, featureId, column, value) : prev
    );
  };

  const handleAddImportedColumn = (columnName: string) => {
    setImportedLayer((prev) =>
      prev ? addImportedColumn(prev, columnName) : prev
    );
  };

  const handleDeleteImportedRow = (featureId: string) => {
    setImportedLayer((prev) =>
      prev ? removeImportedFeature(prev, featureId) : prev
    );
  };

  const handleZoomImportedLayer = () => {
    if (!importedLayer || importedLayer.features.length === 0) return;
    setShowImportedLayer(true);
    issueViewport({
      kind: 'filtered',
      features: importedLayer.features,
      boundaries: [],
    });
  };

  const handleClearImportedLayer = () => {
    if (selected?.properties.layer === 'capa_importada') {
      setSelected(null);
    }
    setImportedLayer(null);
    setShowImportedLabels(false);
    setIsEditingImported(false);
  };

  const legendWithImported = useMemo(() => {
    const base = legendItems.length > 0 ? legendItems : DEFAULT_LEGEND;
    if (!importedLayer) return base;
    return [
      ...base,
      {
        capa: 'capa_importada' as LayerKind,
        categoria: `Importada: ${importedLayer.layerName} (solo navegador)`,
        color: '#0D9488',
        tipos: [],
      },
    ];
  }, [legendItems, importedLayer]);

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

  const statusTone =
    state === 'loading'
      ? 'loading'
      : state !== 'ready'
        ? 'error'
        : isLocalMode
          ? 'local'
          : 'live';
  const stateLabel =
    state === 'loading'
      ? 'Conectando'
      : state !== 'ready'
        ? 'Sin conexión'
        : isLocalMode
          ? 'Modo local'
          : 'En línea';
  const sheetNoun =
    layer === 'edificio'
      ? 'edificios'
      : layer === 'punto_interes'
        ? 'accesos'
        : layer === 'via'
          ? 'senderos'
          : layer === 'candidato_pendiente'
            ? 'candidatos'
            : 'campos deportivos';
  const appClass = [
    'app-shell',
    sheetOpen ? 'sheet-open' : '',
    activeSelected ? 'has-selection' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <main className={appClass}>
      <MapView
        layers={groupedLayers}
        boundaries={boundaries}
        importedFeatures={importedLayer?.features || []}
        isLocalMode={isLocalMode}
        showPendingLayer={showPendingLayer}
        showBoundariesLayer={showBoundariesLayer}
        showImportedLayer={showImportedLayer}
        showImportedLabels={showImportedLabels}
        selected={activeSelected}
        viewportCommand={viewportCommand}
        onSelect={handleSelectFeature}
      />

      <div className="map-vignette" aria-hidden="true" />

      <section
        className={`dock glass${dockOpen ? ' is-open' : ''}`}
        aria-label="Panel de control del mapa"
      >
        <header className="dock-head">
          <span className="app-mark" aria-hidden="true">
            <MapPinned size={17} strokeWidth={2.2} />
          </span>
          <div className="dock-id">
            <h1>
              SIG Deportivo <strong>UAGRM</strong>
            </h1>
            <p>Grupo 18 · Campos deportivos</p>
          </div>
          <span className="status-pill" title={statusText}>
            <span className={`dot dot--${statusTone}`} aria-hidden="true" />
            <span className="status-pill__label">{stateLabel}</span>
          </span>
          <button
            type="button"
            className="dock-toggle"
            aria-expanded={dockOpen}
            aria-controls="control-dock-body"
            aria-label={
              dockOpen
                ? 'Contraer panel de control'
                : 'Expandir panel de control'
            }
            onClick={() => setDockOpen((value) => !value)}
          >
            <ChevronUp
              size={16}
              className={dockOpen ? undefined : 'is-flipped'}
            />
          </button>
        </header>

        <div className="dock-body" id="control-dock-body">
          <div className="dock-body-inner">
            <div className="dock-scroll">
              {isLocalMode && (
                <p className="mode-note">
                  <Radar size={14} aria-hidden="true" />
                  <span>
                    <strong>Modo local.</strong>{' '}
                    {modeWarning ||
                      'Candidatos y límites OSM pendientes de verificación. No es publicación oficial UAGRM.'}
                  </span>
                </p>
              )}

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

              <div className="dock-divider" />

              {sedesWithBbox.length > 0 && (
                <div className="dock-row">
                    <span className="dock-row__label">
                      <Compass size={12} aria-hidden="true" />
                      Centrar en sede
                    </span>
                  <div className="filter-row">
                    {sedesWithBbox.map((s) => (
                      <button
                        key={s.codigo}
                        type="button"
                        className="chip chip--ghost"
                        onClick={() => handleCenterSede(s.bbox)}
                        title={s.nombre}
                      >
                        {s.codigo}
                      </button>
                    ))}
                    <button
                      type="button"
                      className="chip chip--ghost"
                      onClick={handleCenterAllSedes}
                    >
                      Ver todas
                    </button>
                  </div>
                </div>
              )}

              {isLocalMode && (
                <div className="dock-row">
                  <span className="dock-row__label">Capas de trabajo</span>
                  <div className="filter-row">
                    <button
                      type="button"
                      className="chip chip--amber"
                      aria-pressed={showPendingLayer}
                      onClick={handleTogglePendingLayer}
                    >
                      {showPendingLayer ? (
                        <Eye size={13} aria-hidden="true" />
                      ) : (
                        <EyeOff size={13} aria-hidden="true" />
                      )}
                      Candidatos
                      <span className="chip__count">{pendingFilteredCount}</span>
                    </button>
                    <button
                      type="button"
                      className="chip chip--violet"
                      aria-pressed={showBoundariesLayer}
                      onClick={() => setShowBoundariesLayer((value) => !value)}
                    >
                      {showBoundariesLayer ? (
                        <Eye size={13} aria-hidden="true" />
                      ) : (
                        <EyeOff size={13} aria-hidden="true" />
                      )}
                      Límites OSM
                      <span className="chip__count">{boundaries.length}</span>
                    </button>
                  </div>
                </div>
              )}

              <button
                type="button"
                className="dock-action"
                onClick={openLocalData}
                aria-label="Abrir el cargador de datos ArcGIS en el navegador"
              >
                <FileUp size={15} aria-hidden="true" />
                <span className="dock-action__text">
                  <strong>Datos locales / ArcGIS</strong>
                  <span>
                    {importedLayer
                      ? `${importedLayer.features.length} entidades · ${importedLayer.layerName}`
                      : 'Cargar .shp, .zip o .geojson en el navegador'}
                  </span>
                </span>
                <ChevronRight
                  size={14}
                  className="dock-action__go"
                  aria-hidden="true"
                />
              </button>

              <div className="dock-status" role="status">
                <span>{statusText}</span>
                {state !== 'loading' && state !== 'ready' && (
                  <button
                    type="button"
                    className="link-btn"
                    onClick={() => setRetry((value) => value + 1)}
                  >
                    <RefreshCw size={12} aria-hidden="true" />
                    Reintentar
                  </button>
                )}
              </div>

              {hiddenMatchWarning && (
                <div className="inline-alert" role="note">
                  <span>
                    {hasActiveFilters
                      ? `${pendingFilteredCount} candidatos coinciden con tu búsqueda, pero la capa está oculta.`
                      : `Capa de candidatos (${pendingFilteredCount}) deshabilitada por defecto.`}
                  </span>
                  <button
                    type="button"
                    className="link-btn"
                    onClick={() => {
                      setPendingManuallyHidden(false);
                      setShowPendingLayer(true);
                    }}
                  >
                    <Eye size={12} aria-hidden="true" />
                    Mostrar
                  </button>
                </div>
              )}

              {!activeSelected && features.length > 0 && !hasActiveFilters && (
                <p className="dock-hint">
                  Toca una instalación en el mapa para abrir su ficha.
                </p>
              )}
            </div>
          </div>
        </div>
      </section>

      {activeSelected && (
        <aside
          className="details-panel glass"
          aria-label="Ficha de la instalación"
        >
          <button
            type="button"
            className="panel-close"
            aria-label="Cerrar ficha"
            onClick={() => setSelected(null)}
          >
            <X size={15} />
          </button>
          <SportsDetails
            feature={activeSelected}
            isEditingImported={isEditingImported}
            onUpdateImportedAttr={handleUpdateImportedAttr}
          />
        </aside>
      )}

      <MapLegend items={legendWithImported} />

      <AttributesSheet
        open={sheetOpen}
        onToggle={handleToggleSheet}
        tab={sheetTab}
        onTabChange={setSheetTab}
        features={features}
        totalCount={all.length}
        noun={sheetNoun}
        confirmedCount={confirmedFilteredCount}
        pendingCount={pendingFilteredCount}
        isLocalMode={isLocalMode}
        selected={activeSelected}
        onSelect={handleSelectFeature}
        importedLayer={importedLayer}
        showImportedLayer={showImportedLayer}
        showImportedLabels={showImportedLabels}
        isEditingImported={isEditingImported}
        onImport={handleImportShapefile}
        onToggleImportedLayer={() => setShowImportedLayer((value) => !value)}
        onToggleImportedLabels={() => setShowImportedLabels((value) => !value)}
        onToggleImportedEdit={() => setIsEditingImported((value) => !value)}
        onZoomImported={handleZoomImportedLayer}
        onClearImported={handleClearImportedLayer}
        onUpdateImportedAttr={handleUpdateImportedAttr}
        onAddImportedColumn={handleAddImportedColumn}
        onDeleteImportedRow={handleDeleteImportedRow}
      />
    </main>
  );
}

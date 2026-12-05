import { useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronRight,
  ChevronUp,
  Download,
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
import {
  fetchArcGisPackageInfo,
  fetchMapBundle,
} from '../features/sports/sports.api';
import {
  addImportedColumn,
  removeImportedFeature,
  updateImportedFeatureAttr,
  type ImportedShapefileResult,
} from '../shared/utils/shapefileImport';
import type {
  ArcGisPackageInfo,
  LayerKind,
  LegendItem,
  SedeItem,
  SourceViewMode,
  SportsFeature,
} from '../features/sports/sports.types';
import {
  computeFacetOptions,
  extractFeatureOrigin,
  extractFeatureStatus,
  featureKey,
  filterBoundariesBySede,
  filterFeatures,
  groupByLayer,
  type FilterCriteria,
} from '../shared/utils/filter';
import { ApiError } from '../shared/api/client';
import {
  CATEGORY_LABELS,
  formatSportLabel,
} from '../shared/utils/searchDictionary';
import {
  DEFAULT_BASEMAP,
  DEFAULT_LEGEND,
  STATUS_MESSAGES,
  computeViewportForState,
  layerAccentColor,
  type BasemapId,
  type ViewportCommand,
  type ViewportCommandPayload,
} from '../features/map/mapConfig';

function tagLayer(features: SportsFeature[], layer: LayerKind): SportsFeature[] {
  return features.map((f) => ({
    ...f,
    properties: { ...f.properties, layer: f.properties.layer || layer },
  }));
}

function cleanModeWarning(raw?: string | null): string {
  const fallback =
    'Visualización de trabajo con candidatos OSM (ODbL) y digitalizaciones manuales pendientes de verificación. No constituye publicación oficial UAGRM.';
  if (!raw || !raw.trim()) return fallback;
  return raw
    .replace(/^MODO DE TRABAJO LOCAL\s*\(GeoJSON\)\s*[—–-]\s*/i, '')
    .trim();
}

export default function App() {
  const [all, setAll] = useState<SportsFeature[]>([]);
  const [boundaries, setBoundaries] = useState<SportsFeature[]>([]);
  const [sedesCatalog, setSedesCatalog] = useState<SedeItem[]>([]);
  const [legendItems, setLegendItems] = useState<LegendItem[]>([]);
  const [mode, setMode] = useState<'postgis' | 'local_geojson'>('postgis');
  const [modeWarning, setModeWarning] = useState<string | null>(null);
  const [arcgisPkg, setArcgisPkg] = useState<ArcGisPackageInfo | null>(null);
  const [state, setState] = useState('loading');
  const [retry, setRetry] = useState(0);

  // Basemap provider (OpenStreetMap default; Esri Dark Gray optional alternative)
  const [basemap, setBasemap] = useState<BasemapId>(DEFAULT_BASEMAP);

  // Filters (single source of truth shared between sede shortcuts and FilterPanel)
  const [q, setQ] = useState('');
  const [layer, setLayer] = useState<LayerKind | ''>('');
  const [statusFilter, setStatusFilter] = useState<'' | 'confirmado' | 'pendiente'>('');
  const [sourceView, setSourceView] = useState<SourceViewMode>('reconciled');
  const [sede, setSede] = useState('');
  const [categoria, setCategoria] = useState('');
  const [sport, setSport] = useState('');
  const [filterNotice, setFilterNotice] = useState<string | null>(null);

  // Layer visibility in local mode: pending candidates are OFF by default
  const [showPendingLayer, setShowPendingLayer] = useState(false);
  const [pendingManuallyHidden, setPendingManuallyHidden] = useState(false);
  const [showBoundariesLayer, setShowBoundariesLayer] = useState(true);

  // Client-only imported Shapefile layer (never persisted to backend/DB; independent of main filters)
  const [importedLayer, setImportedLayer] =
    useState<ImportedShapefileResult | null>(null);
  const [showImportedLayer, setShowImportedLayer] = useState(true);
  const [showImportedLabels, setShowImportedLabels] = useState(false);
  const [isEditingImported, setIsEditingImported] = useState(false);

  // Selection & unified viewport command (no competing zoom effects)
  const [selected, setSelected] = useState<SportsFeature | null>(null);
  const seqRef = useRef(1);
  const [viewportCommand, setViewportCommand] = useState<ViewportCommand | null>(null);

  // Floating Liquid Glass chrome (map-first layout)
  const [dockOpen, setDockOpen] = useState(
    () => typeof window === 'undefined' || window.innerWidth > 900
  );
  const [sheetOpen, setSheetOpen] = useState(false);
  const [sheetTab, setSheetTab] = useState<'data' | 'local'>('data');

  const issueViewport = (cmd: ViewportCommandPayload | null) => {
    if (!cmd) return;
    seqRef.current += 1;
    setViewportCommand({ ...cmd, seq: seqRef.current });
  };

  useEffect(() => {
    const controller = new AbortController();
    setState('loading');
    fetchArcGisPackageInfo(controller.signal)
      .then((info) => setArcgisPkg(info))
      .catch(() => setArcgisPkg(null));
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
        const loadedSedes = bundle.sedes || [];
        setAll(merged);
        setBoundaries(loadedBoundaries);
        setSedesCatalog(loadedSedes);
        setLegendItems(bundle.leyenda || []);
        setMode(isLocal ? 'local_geojson' : 'postgis');
        setModeWarning(bundle.warning || null);
        setState('ready');
        // Initial single viewport framing on confirmed features or sedes/boundaries
        const confirmedInit = merged.filter(
          (f) => extractFeatureStatus(f) === 'confirmado'
        );
        const sedesInit = loadedSedes.filter(
          (s): s is SedeItem & { bbox: [number, number, number, number] } =>
            Boolean(s.bbox)
        );
        issueViewport(
          computeViewportForState({
            sede: '',
            visibleFeatures: confirmedInit,
            visibleBoundaries: loadedBoundaries,
            sedesWithBbox: sedesInit,
            hasActiveFilters: false,
          })
        );
      })
      .catch((e) => {
        if (e.name !== 'AbortError') {
          setState(e instanceof ApiError ? e.code : 'NETWORK_ERROR');
        }
      });
    return () => controller.abort();
  }, [retry]);

  const isLocalMode = mode === 'local_geojson';
  const effectiveSourceView: SourceViewMode = isLocalMode ? sourceView : '';
  const hasActiveFilters = Boolean(
    q.trim() || layer || statusFilter || sede || categoria || sport
  );

  // Strict sede isolation for university boundaries
  const visibleBoundaries = useMemo(
    () => filterBoundariesBySede(boundaries, sede),
    [boundaries, sede]
  );

  const criteria: FilterCriteria = useMemo(
    () => ({
      q,
      sede,
      categoria,
      sport,
      layer,
      status: statusFilter,
      sourceView: effectiveSourceView,
    }),
    [q, sede, categoria, sport, layer, statusFilter, effectiveSourceView]
  );

  const sourceScopedAll = useMemo(
    () =>
      filterFeatures(all, {
        sourceView: effectiveSourceView,
      }),
    [all, effectiveSourceView]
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

  // Source counts for transparent reporting (never conflating raw origin, unique reconciled, and confirmed)
  const sourceCounts = useMemo(() => {
    const reconciled = all.filter(
      (f) =>
        extractFeatureStatus(f) === 'confirmado' ||
        f.properties.reconciliado_unico !== false
    ).length;
    const osm = all.filter((f) => extractFeatureOrigin(f) === 'osm').length;
    const manual = all.filter(
      (f) => extractFeatureOrigin(f) === 'digitalizacion_manual'
    ).length;
    return { reconciled, osm, manual, all: all.length };
  }, [all]);

  // Clear selection if it was filtered out (including boundaries of other sedes; imported layers stay inspectable)
  useEffect(() => {
    if (!selected) return;
    if (selected.properties.layer === 'capa_importada') return;
    if (selected.properties.layer === 'limite_candidato') {
      if (
        !visibleBoundaries.some((b) => featureKey(b) === featureKey(selected))
      ) {
        setSelected(null);
      }
      return;
    }
    if (!features.some((f) => featureKey(f) === featureKey(selected))) {
      setSelected(null);
    }
  }, [features, visibleBoundaries, selected]);

  const sedesWithBbox = useMemo(
    () =>
      sedesCatalog.filter(
        (s): s is SedeItem & { bbox: [number, number, number, number] } =>
          Boolean(s.bbox)
      ),
    [sedesCatalog]
  );

  // Single unified viewport controller for filter/sede changes (zero competing effects)
  const prevFilterSig = useRef<string | null>(null);
  useEffect(() => {
    if (state !== 'ready') return;
    const sig = JSON.stringify(criteria);
    if (prevFilterSig.current === null) {
      prevFilterSig.current = sig;
      return;
    }
    if (sig === prevFilterSig.current) return;
    prevFilterSig.current = sig;

    let effectiveShowPending = showPendingLayer;
    if (
      isLocalMode &&
      hasActiveFilters &&
      groupedLayers.candidato_pendiente.length > 0 &&
      !pendingManuallyHidden
    ) {
      effectiveShowPending = true;
      setShowPendingLayer(true);
    }

    const visibleOnMap = [
      ...groupedLayers.area,
      ...groupedLayers.edificio,
      ...groupedLayers.punto_interes,
      ...groupedLayers.via,
      ...(isLocalMode && effectiveShowPending
        ? groupedLayers.candidato_pendiente
        : []),
    ];

    issueViewport(
      computeViewportForState({
        sede,
        visibleFeatures: visibleOnMap,
        visibleBoundaries,
        sedesWithBbox,
        hasActiveFilters,
      })
    );
  }, [
    state,
    criteria,
    hasActiveFilters,
    isLocalMode,
    groupedLayers,
    showPendingLayer,
    pendingManuallyHidden,
    sede,
    visibleBoundaries,
    sedesWithBbox,
  ]);

  const confirmedFilteredCount =
    groupedLayers.area.length +
    groupedLayers.edificio.length +
    groupedLayers.punto_interes.length +
    groupedLayers.via.length;
  const pendingFilteredCount = groupedLayers.candidato_pendiente.length;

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

  const reframeCurrentState = (targetSede: string) => {
    const targetBoundaries = filterBoundariesBySede(boundaries, targetSede);
    const targetFeatures = filterFeatures(all, {
      ...criteria,
      sede: targetSede,
    });
    const targetGrouped = groupByLayer(targetFeatures);
    const effectiveShowPending =
      showPendingLayer ||
      (isLocalMode &&
        Boolean(
          targetSede || q.trim() || layer || statusFilter || categoria || sport
        ) &&
        targetGrouped.candidato_pendiente.length > 0 &&
        !pendingManuallyHidden);
    const visibleOnMap = [
      ...targetGrouped.area,
      ...targetGrouped.edificio,
      ...targetGrouped.punto_interes,
      ...targetGrouped.via,
      ...(isLocalMode && effectiveShowPending
        ? targetGrouped.candidato_pendiente
        : []),
    ];
    issueViewport(
      computeViewportForState({
        sede: targetSede,
        visibleFeatures: visibleOnMap,
        visibleBoundaries: targetBoundaries,
        sedesWithBbox,
        hasActiveFilters: Boolean(
          q.trim() || layer || statusFilter || targetSede || categoria || sport
        ),
      })
    );
  };

  // Single unified sede handler used by both FilterPanel and sede quick-bar
  const handleSelectSede = (nextSede: string) => {
    setFilterNotice(null);
    if (nextSede === sede) {
      setSelected(null);
      reframeCurrentState(nextSede);
      return;
    }
    setSelected(null);
    setSede(nextSede);
  };

  const handleShowAllSedes = () => {
    setFilterNotice(null);
    if (sede === '') {
      setSelected(null);
      reframeCurrentState('');
      return;
    }
    setSelected(null);
    setSede('');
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
        color: layerAccentColor('capa_importada', basemap),
        tipos: [],
      },
    ];
  }, [legendItems, importedLayer, basemap]);

  const handleClearFilters = () => {
    setQ('');
    setLayer('');
    setStatusFilter('');
    setSede('');
    setCategoria('');
    setSport('');
    setSourceView('reconciled');
    setFilterNotice(null);
    setSelected(null);
    setShowPendingLayer(false);
    setPendingManuallyHidden(false);
    const clearedCriteria: FilterCriteria = {
      q: '',
      sede: '',
      categoria: '',
      sport: '',
      layer: '',
      status: '',
      sourceView: isLocalMode ? 'reconciled' : '',
    };
    prevFilterSig.current = JSON.stringify(clearedCriteria);
    const confirmedOnly = all.filter(
      (f) => extractFeatureStatus(f) === 'confirmado'
    );
    issueViewport(
      computeViewportForState({
        sede: '',
        visibleFeatures: confirmedOnly,
        visibleBoundaries: boundaries,
        sedesWithBbox,
        hasActiveFilters: false,
      })
    );
  };

  const hiddenMatchWarning =
    isLocalMode && !showPendingLayer && pendingFilteredCount > 0;

  const emptyCombinationDetail = useMemo(() => {
    const parts: string[] = [];
    if (sede) parts.push(`Sede: ${sedeNames[sede] || sede}`);
    if (sport) parts.push(`Deporte: ${formatSportLabel(sport)}`);
    if (categoria) {
      parts.push(`Categoría: ${CATEGORY_LABELS[categoria] || categoria}`);
    }
    if (q.trim()) parts.push(`Búsqueda: "${q.trim()}"`);
    if (statusFilter === 'confirmado') parts.push('Estado: Solo confirmados');
    if (statusFilter === 'pendiente') parts.push('Estado: Solo pendientes');
    if (parts.length === 0) {
      return 'No se encontraron instalaciones para los filtros seleccionados.';
    }
    return `Sin resultados para ${parts.join(' · ')}.${sede ? ' El mapa permanece centrado únicamente en la sede seleccionada.' : ''}`;
  }, [sede, sedeNames, sport, categoria, q, statusFilter]);

  const statusText =
    state === 'loading'
      ? 'Cargando capas de infraestructura…'
      : state !== 'ready'
        ? STATUS_MESSAGES[state] || STATUS_MESSAGES.SERVER_ERROR
        : features.length === 0
          ? hasActiveFilters
            ? emptyCombinationDetail
            : 'Sin instalaciones verificadas publicadas. El inventario está en preparación.'
          : isLocalMode
            ? `Mostrando ${features.length} de ${sourceScopedAll.length} registros (${confirmedFilteredCount} confirmados · ${pendingFilteredCount} pendientes${sede ? ` · Sede ${sede}` : ''}).`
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
            ? 'pendientes'
            : sourceView === ''
              ? 'registros de origen'
              : 'instalaciones';

  const sourceSummary = isLocalMode
    ? `${sourceCounts.reconciled} únicas conciliadas · ${sourceCounts.osm} OSM · ${sourceCounts.manual} dig. · ${confirmedFilteredCount} conf.`
    : undefined;

  const arcgisHref =
    arcgisPkg?.available && arcgisPkg.download_url
      ? arcgisPkg.status === 'definitivo'
        ? arcgisPkg.download_url
        : `${arcgisPkg.download_url}?variant=${sourceView === 'osm' ? 'osm' : 'conciliado'}`
      : null;

  const pkgStatusLabel =
    arcgisPkg?.status === 'definitivo'
      ? 'Definitivo'
      : sourceView === 'osm'
        ? 'Preliminar · OSM'
        : 'Preliminar';

  const appClass = [
    'app-shell',
    `basemap-${basemap}`,
    sheetOpen ? 'sheet-open' : '',
    activeSelected ? 'has-selection' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <main className={appClass}>
      <MapView
        layers={groupedLayers}
        boundaries={visibleBoundaries}
        importedFeatures={importedLayer?.features || []}
        isLocalMode={isLocalMode}
        basemap={basemap}
        onBasemapChange={setBasemap}
        showPendingLayer={showPendingLayer}
        onTogglePendingLayer={handleTogglePendingLayer}
        showBoundariesLayer={showBoundariesLayer}
        onToggleBoundariesLayer={() => setShowBoundariesLayer((v) => !v)}
        showImportedLayer={showImportedLayer}
        onToggleImportedLayer={() => setShowImportedLayer((v) => !v)}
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
                    <strong>Modo local (GeoJSON):</strong>{' '}
                    {cleanModeWarning(modeWarning)}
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

              <div className="dock-counters" aria-label="Resumen del inventario">
                <span className="dock-counter">
                  Visibles <strong>{features.length}</strong> /{' '}
                  {sourceScopedAll.length}
                </span>
                {isLocalMode && (
                  <>
                    <span
                      className="dock-counter dock-counter--amber"
                      title="Instalaciones únicas conciliadas sin duplicar solapes OSM"
                    >
                      Únicas <strong>{sourceCounts.reconciled}</strong>
                    </span>
                    <span
                      className="dock-counter"
                      title="Registros brutos por fuente antes de conciliar"
                    >
                      <strong>{sourceCounts.osm}</strong> OSM ·{' '}
                      <strong>{sourceCounts.manual}</strong> dig.
                    </span>
                  </>
                )}
                {importedLayer && (
                  <span
                    className="dock-counter dock-counter--cyan"
                    title="Capa temporal en navegador; independiente de los filtros principales"
                  >
                    Local <strong>{importedLayer.features.length}</strong>
                  </span>
                )}
              </div>

              <div className="dock-actions-grid">
                <button
                  type="button"
                  className="dock-action"
                  onClick={openLocalData}
                  aria-label="Abrir visor y editor local de Shapefile o GeoJSON en el navegador"
                >
                  <FileUp size={15} aria-hidden="true" />
                  <span className="dock-action__text">
                    <strong>Datos locales / Editor .shp</strong>
                    <span>
                      {importedLayer
                        ? `${importedLayer.features.length} entidades · ${importedLayer.layerName}`
                        : 'Cargar, editar y exportar .shp/.zip en el navegador'}
                    </span>
                  </span>
                  <ChevronRight
                    size={14}
                    className="dock-action__go"
                    aria-hidden="true"
                  />
                </button>

                {arcgisHref && (
                  <a
                    href={arcgisHref}
                    download
                    className={`dock-action dock-action--arcgis${
                      arcgisPkg?.status === 'definitivo'
                        ? ' dock-action--definitive'
                        : ''
                    }`}
                    title={
                      arcgisPkg?.warning ||
                      'Paquete definitivo ArcGIS generado desde la fuente canónica (.shp/.shx/.dbf/.prj/.cpg + CSV + GeoJSON, EPSG:4326)'
                    }
                  >
                    <Download size={15} aria-hidden="true" />
                    <span className="dock-action__text">
                      <strong>Descargar paquete ArcGIS (.zip)</strong>
                      <span>
                        Shapefiles EPSG:4326 sincronizados con la web
                      </span>
                    </span>
                    <span className="pkg-status-tag">{pkgStatusLabel}</span>
                  </a>
                )}
              </div>

              <FilterPanel
                layer={layer}
                status={statusFilter}
                sourceView={sourceView}
                sede={sede}
                categoria={categoria}
                sport={sport}
                isLocalMode={isLocalMode}
                sourceCounts={sourceCounts}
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
                onSourceView={(val) => {
                  setFilterNotice(null);
                  setSourceView(val);
                }}
                onSede={handleSelectSede}
                onShowAllSedes={handleShowAllSedes}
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
                      Pendientes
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
                      <span className="chip__count">
                        {visibleBoundaries.length}
                      </span>
                    </button>
                  </div>
                </div>
              )}

              <div
                className={`dock-status${
                  state === 'ready' && features.length === 0 && hasActiveFilters
                    ? ' dock-status--empty'
                    : ''
                }`}
                role="status"
              >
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
                      ? `${pendingFilteredCount} registros pendientes coinciden con tu filtro, pero la capa está oculta.`
                      : `Capa de trabajo pendiente (${pendingFilteredCount}) deshabilitada por defecto para no mezclarla con confirmados.`}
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
                  Toca una instalación en el mapa o abre la tabla inferior para
                  inspeccionar su ficha.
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

      <MapLegend items={legendWithImported} basemap={basemap} />

      <AttributesSheet
        open={sheetOpen}
        onToggle={handleToggleSheet}
        tab={sheetTab}
        onTabChange={setSheetTab}
        features={features}
        totalCount={sourceScopedAll.length}
        noun={sheetNoun}
        emptyMessage={hasActiveFilters ? emptyCombinationDetail : undefined}
        sourceSummary={sourceSummary}
        confirmedCount={confirmedFilteredCount}
        pendingCount={pendingFilteredCount}
        isLocalMode={isLocalMode}
        sourceView={sourceView}
        basemap={basemap}
        arcgisPkg={arcgisPkg}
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

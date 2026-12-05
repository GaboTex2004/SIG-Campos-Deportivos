import { useEffect, useMemo, useRef, useState } from 'react';
import { Compass, Download, Eye, EyeOff, MapPinned, RefreshCw } from 'lucide-react';
import MapView from '../features/map/MapView';
import MapLegend from '../features/map/MapLegend';
import SportsDetails from '../features/sports/SportsDetails';
import SportsTable from '../features/sports/SportsTable';
import ShapefileImportPanel from '../features/sports/ShapefileImportPanel';
import ImportedAttributesTable from '../features/sports/ImportedAttributesTable';
import SearchBar from '../features/search/SearchBar';
import FilterPanel from '../features/search/FilterPanel';
import { fetchArcGisPackageInfo, fetchMapBundle } from '../features/sports/sports.api';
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
  DEFAULT_LEGEND,
  STATUS_MESSAGES,
  computeViewportForState,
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

  // Filters (single source of truth for top sede bar + sidebar filters)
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
      if (!visibleBoundaries.some((b) => featureKey(b) === featureKey(selected))) {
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

  const totalConfirmed = useMemo(
    () => all.filter((f) => extractFeatureStatus(f) === 'confirmado').length,
    [all]
  );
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
  };

  const reframeCurrentState = (targetSede: string) => {
    const targetBoundaries = filterBoundariesBySede(boundaries, targetSede);
    const targetFeatures = filterFeatures(all, { ...criteria, sede: targetSede });
    const targetGrouped = groupByLayer(targetFeatures);
    const effectiveShowPending =
      showPendingLayer ||
      (isLocalMode &&
        Boolean(targetSede || q.trim() || layer || statusFilter || categoria || sport) &&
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

  // Top sede bar & sidebar sede dropdown share ONE state (`sede`)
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
    const clearedCriteria: FilterCriteria = {
      q: '',
      sede: '',
      categoria: '',
      sport: '',
      layer: '',
      status: '',
      sourceView: effectiveSourceView,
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
            ? `Mostrando ${features.length} de ${sourceScopedAll.length} registros en la vista actual (${confirmedFilteredCount} confirmados · ${pendingFilteredCount} pendientes${sede ? ` · Sede ${sede}` : ''}).`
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
          <strong>Modo de trabajo local (GeoJSON):</strong>{' '}
          {cleanModeWarning(modeWarning)}
        </div>
      )}
      <main>
        <aside>
          <details open>
            <summary>Buscar y explorar</summary>
            <p>
              {isLocalMode
                ? 'Explora instalaciones confirmadas, digitalizaciones manuales y candidatos OSM diferenciados por fuente y estado.'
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
          <ShapefileImportPanel
            importedLayer={importedLayer}
            showLayer={showImportedLayer}
            showLabels={showImportedLabels}
            isEditing={isEditingImported}
            onImport={handleImportShapefile}
            onToggleLayer={() => setShowImportedLayer((v) => !v)}
            onToggleLabels={() => setShowImportedLabels((v) => !v)}
            onToggleEdit={() => setIsEditingImported((v) => !v)}
            onZoomToLayer={handleZoomImportedLayer}
            onClear={handleClearImportedLayer}
          />
          <SportsDetails
            feature={activeSelected}
            isEditingImported={isEditingImported}
            onUpdateImportedAttr={handleUpdateImportedAttr}
          />
          <p className="note">
            Inventario en preparación. No se publican candidatos ni
            digitalizaciones sin verificar su pertenencia a la UAGRM.
          </p>
        </aside>
        <div className="content">
          <div className="map-heading">
            <h2>Mapa de infraestructura</h2>
            <div className="counters" aria-label="Contadores de instalaciones">
              <span className="counter counter-total">
                Filtrados: <strong>{features.length}</strong> / {sourceScopedAll.length}
              </span>
              <span className="counter counter-confirmed">
                Confirmados: <strong>{confirmedFilteredCount}</strong>
                {totalConfirmed !== confirmedFilteredCount ? ` / ${totalConfirmed}` : ''}
              </span>
              {isLocalMode && (
                <>
                  <span
                    className="counter counter-pending"
                    title="Instalaciones únicas sin duplicar solapes entre OSM y digitalización manual"
                  >
                    Únicas conciliadas: <strong>{sourceCounts.reconciled}</strong>
                  </span>
                  <span
                    className="counter counter-origin"
                    title="Registros brutos por fuente original antes de conciliar"
                  >
                    Origen: <strong>{sourceCounts.osm}</strong> OSM ·{' '}
                    <strong>{sourceCounts.manual}</strong> dig.
                  </span>
                  <span className="counter counter-boundary">
                    Límites OSM (ref.): <strong>{visibleBoundaries.length}</strong>
                    {sede && boundaries.length > visibleBoundaries.length
                      ? ` / ${boundaries.length}`
                      : ''}
                  </span>
                </>
              )}
              {importedLayer && (
                <span
                  className="counter counter-imported"
                  title="Capa temporal en navegador; independiente de los filtros de sede/deporte"
                >
                  Importada (independiente):{' '}
                  <strong>{importedLayer.features.length}</strong>
                </span>
              )}
            </div>
          </div>

          <div className="toolbar-row">
            {sedesWithBbox.length > 0 && (
              <div className="sede-bar" aria-label="Filtrar y centrar por sede universitaria">
                <span className="sede-bar-label">
                  <Compass size={14} /> Sedes:
                </span>
                {sedesWithBbox.map((s) => (
                  <button
                    key={s.codigo}
                    type="button"
                    aria-pressed={sede === s.codigo}
                    className={sede === s.codigo ? 'btn-active-sede' : undefined}
                    onClick={() => handleSelectSede(s.codigo)}
                    title={s.nombre}
                  >
                    {s.codigo}
                  </button>
                ))}
                <button
                  type="button"
                  aria-pressed={sede === ''}
                  className={sede === '' ? 'btn-active-sede' : undefined}
                  onClick={handleShowAllSedes}
                >
                  Ver todas
                </button>
              </div>
            )}

            <div className="layer-toggles" aria-label="Capas y exportación cartográfica">
              {isLocalMode && (
                <>
                  <button
                    type="button"
                    aria-pressed={showPendingLayer}
                    className={showPendingLayer ? 'btn-active-pending' : undefined}
                    onClick={handleTogglePendingLayer}
                  >
                    {showPendingLayer ? <Eye size={14} /> : <EyeOff size={14} />}
                    Pendientes ({pendingFilteredCount})
                  </button>
                  <button
                    type="button"
                    aria-pressed={showBoundariesLayer}
                    className={showBoundariesLayer ? 'btn-active-boundary' : undefined}
                    onClick={() => setShowBoundariesLayer((v) => !v)}
                  >
                    {showBoundariesLayer ? <Eye size={14} /> : <EyeOff size={14} />}
                    Límites OSM ({visibleBoundaries.length})
                  </button>
                </>
              )}
              {arcgisPkg?.available && arcgisPkg.download_url && (
                <a
                  href={
                    arcgisPkg.status === 'definitivo'
                      ? arcgisPkg.download_url
                      : `${arcgisPkg.download_url}?variant=${sourceView === 'osm' ? 'osm' : 'conciliado'}`
                  }
                  download
                  className={
                    arcgisPkg.status === 'definitivo'
                      ? 'btn-download-arcgis btn-download-definitive'
                      : 'btn-download-arcgis'
                  }
                  title={
                    arcgisPkg.warning ||
                    'Paquete definitivo ArcGIS (.shp/.shx/.dbf/.prj/.cpg + CSV + GeoJSON, EPSG:4326)'
                  }
                >
                  <Download size={14} />
                  Descargar paquete ArcGIS (.zip)
                  <span className="pkg-status-tag">
                    {arcgisPkg.status === 'definitivo'
                      ? 'Definitivo'
                      : sourceView === 'osm'
                        ? 'Preliminar · OSM'
                        : 'Preliminar'}
                  </span>
                </a>
              )}
            </div>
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
                  ? `Hay ${pendingFilteredCount} registros pendientes que coinciden con tu filtro, pero la capa de pendientes está oculta.`
                  : `Capa de trabajo pendiente (${pendingFilteredCount}) deshabilitada por defecto para no mezclarla con datos confirmados.`}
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
            boundaries={visibleBoundaries}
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
          <MapLegend items={legendWithImported} />
          {importedLayer && (
            <ImportedAttributesTable
              layerName={importedLayer.layerName}
              features={importedLayer.features}
              columns={importedLayer.columns}
              isEditing={isEditingImported}
              selected={activeSelected}
              onSelect={handleSelectFeature}
              onUpdateAttr={handleUpdateImportedAttr}
              onAddColumn={handleAddImportedColumn}
              onDeleteRow={handleDeleteImportedRow}
            />
          )}
          <SportsTable
            features={features}
            totalCount={sourceScopedAll.length}
            emptyMessage={hasActiveFilters ? emptyCombinationDetail : undefined}
            selected={activeSelected}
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

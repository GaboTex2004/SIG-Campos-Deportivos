import { ChevronUp, Download, Table2 } from 'lucide-react';
import SportsTable from './SportsTable';
import ShapefileImportPanel from './ShapefileImportPanel';
import ImportedAttributesTable from './ImportedAttributesTable';
import type {
  ArcGisPackageInfo,
  SourceViewMode,
  SportsFeature,
} from './sports.types';
import type { ImportedShapefileResult } from '../../shared/utils/shapefileImport';
import { DEFAULT_BASEMAP, type BasemapId } from '../map/mapConfig';

type SheetTab = 'data' | 'local';

type AttributesSheetProps = {
  open: boolean;
  onToggle: () => void;
  tab: SheetTab;
  onTabChange: (tab: SheetTab) => void;
  features: SportsFeature[];
  totalCount: number;
  noun: string;
  emptyMessage?: string;
  sourceSummary?: string;
  confirmedCount: number;
  pendingCount: number;
  isLocalMode: boolean;
  sourceView: SourceViewMode;
  basemap?: BasemapId;
  arcgisPkg?: ArcGisPackageInfo | null;
  selected: SportsFeature | null;
  onSelect: (feature: SportsFeature) => void;

  importedLayer: ImportedShapefileResult | null;
  showImportedLayer: boolean;
  showImportedLabels: boolean;
  isEditingImported: boolean;
  onImport: (result: ImportedShapefileResult) => void;
  onToggleImportedLayer: () => void;
  onToggleImportedLabels: () => void;
  onToggleImportedEdit: () => void;
  onZoomImported: () => void;
  onClearImported: () => void;
  onUpdateImportedAttr: (
    featureId: string,
    column: string,
    value: string
  ) => void;
  onAddImportedColumn: (columnName: string) => void;
  onDeleteImportedRow: (featureId: string) => void;
};

export default function AttributesSheet({
  open,
  onToggle,
  tab,
  onTabChange,
  features,
  totalCount,
  noun,
  emptyMessage,
  sourceSummary,
  confirmedCount,
  pendingCount,
  isLocalMode,
  sourceView,
  basemap = DEFAULT_BASEMAP,
  arcgisPkg,
  selected,
  onSelect,
  importedLayer,
  showImportedLayer,
  showImportedLabels,
  isEditingImported,
  onImport,
  onToggleImportedLayer,
  onToggleImportedLabels,
  onToggleImportedEdit,
  onZoomImported,
  onClearImported,
  onUpdateImportedAttr,
  onAddImportedColumn,
  onDeleteImportedRow,
}: AttributesSheetProps) {
  const selectedLabel = selected
    ? selected.properties.nombre || selected.properties.codigo
    : null;

  const subtitle = selectedLabel
    ? `Seleccionado: ${selectedLabel}`
    : isLocalMode
      ? sourceSummary ||
        `${confirmedCount} confirmados · ${pendingCount} pendientes`
      : tab === 'local'
        ? 'Visor y editor de capas en el navegador (independiente de filtros)'
        : 'Datos sincronizados con el mapa';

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

  return (
    <section
      className={`sheet glass-strong${open ? ' is-open' : ''}`}
      aria-label="Tabla de atributos"
    >
      <button
        type="button"
        className="sheet-head"
        aria-expanded={open}
        aria-controls="attributes-sheet-body"
        onClick={onToggle}
      >
        <span className="sheet-grip" aria-hidden="true" />
        <span className="sheet-icon" aria-hidden="true">
          <Table2 size={16} />
        </span>
        <span className="sheet-titles">
          <span className="sheet-title-row">
            <span className="sheet-title">
              {features.length} {noun}
            </span>
            <span className="sheet-sep" aria-hidden="true">
              •
            </span>
            <span className="sheet-action">
              {open ? 'Ocultar' : tab === 'local' ? 'Ver datos' : 'Ver tabla'}
            </span>
          </span>
          <span className="sheet-sub">{subtitle}</span>
        </span>
        <span className="sheet-chevron" aria-hidden="true">
          <ChevronUp size={15} />
        </span>
      </button>

      <div className="sheet-body" id="attributes-sheet-body">
        <div className="sheet-body-inner">
          <div className="sheet-content">
            <div className="sheet-tabs">
              <div
                className="sheet-tabs__group"
                role="tablist"
                aria-label="Contenido de la tabla"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={tab === 'data'}
                  className={`tab${tab === 'data' ? ' is-active' : ''}`}
                  onClick={() => onTabChange('data')}
                >
                  Instalaciones ({features.length} / {totalCount})
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={tab === 'local'}
                  className={`tab${tab === 'local' ? ' is-active' : ''}`}
                  onClick={() => onTabChange('local')}
                >
                  Datos locales
                  {importedLayer ? ` (${importedLayer.features.length})` : ''}
                </button>
              </div>

              {arcgisHref && (
                <a
                  href={arcgisHref}
                  download
                  className={
                    arcgisPkg?.status === 'definitivo'
                      ? 'sheet-arcgis-btn sheet-arcgis-btn--definitive'
                      : 'sheet-arcgis-btn'
                  }
                  title={
                    arcgisPkg?.warning ||
                    'Paquete definitivo ArcGIS (.shp/.shx/.dbf/.prj/.cpg + CSV + GeoJSON, EPSG:4326)'
                  }
                >
                  <Download size={13} aria-hidden="true" />
                  <span>Descargar paquete ArcGIS (.zip)</span>
                  <span className="pkg-status-tag">{pkgStatusLabel}</span>
                </a>
              )}
            </div>

            <div className="sheet-scroll">
              {tab === 'data' ? (
                <div role="tabpanel" aria-label="Tabla de instalaciones">
                  <SportsTable
                    features={features}
                    totalCount={totalCount}
                    emptyMessage={emptyMessage}
                    selected={selected}
                    onSelect={onSelect}
                  />
                </div>
              ) : (
                <div
                  className="sheet-local"
                  role="tabpanel"
                  aria-label="Visor y editor de capas locales"
                >
                  <ShapefileImportPanel
                    importedLayer={importedLayer}
                    showLayer={showImportedLayer}
                    showLabels={showImportedLabels}
                    isEditing={isEditingImported}
                    onImport={onImport}
                    onToggleLayer={onToggleImportedLayer}
                    onToggleLabels={onToggleImportedLabels}
                    onToggleEdit={onToggleImportedEdit}
                    onZoomToLayer={onZoomImported}
                    onClear={onClearImported}
                  />

                  {importedLayer && (
                    <ImportedAttributesTable
                      layerName={importedLayer.layerName}
                      features={importedLayer.features}
                      columns={importedLayer.columns}
                      isEditing={isEditingImported}
                      selected={selected}
                      onSelect={onSelect}
                      onUpdateAttr={onUpdateImportedAttr}
                      onAddColumn={onAddImportedColumn}
                      onDeleteRow={onDeleteImportedRow}
                    />
                  )}
                </div>
              )}
            </div>

            <div className="sheet-foot">
              <span>
                Universidad Autónoma Gabriel René Moreno · Trabajo universitario,
                no aplicación institucional oficial
              </span>
              <span>
                {basemap === 'esri_dark'
                  ? '© Esri · OpenStreetMap · Solo lectura'
                  : '© OpenStreetMap contributors · Solo lectura'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

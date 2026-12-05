import { ChevronUp, Table2 } from 'lucide-react';
import SportsTable from './SportsTable';
import ShapefileImportPanel from './ShapefileImportPanel';
import ImportedAttributesTable from './ImportedAttributesTable';
import type { SportsFeature } from './sports.types';
import type { ImportedShapefileResult } from '../../shared/utils/shapefileImport';

type SheetTab = 'data' | 'local';

type AttributesSheetProps = {
  open: boolean;
  onToggle: () => void;
  tab: SheetTab;
  onTabChange: (tab: SheetTab) => void;
  features: SportsFeature[];
  totalCount: number;
  noun: string;
  confirmedCount: number;
  pendingCount: number;
  isLocalMode: boolean;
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
  confirmedCount,
  pendingCount,
  isLocalMode,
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
      ? `${confirmedCount} confirmados · ${pendingCount} candidatos`
      : tab === 'local'
        ? 'Visor y editor de capas en el navegador'
        : 'Datos sincronizados con el mapa';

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
                  Instalaciones ({features.length})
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
            </div>

            <div className="sheet-scroll">
              {tab === 'data' ? (
                <div role="tabpanel" aria-label="Tabla de instalaciones">
                  <SportsTable
                    features={features}
                    totalCount={totalCount}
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
              <span>© OpenStreetMap · Esri · Solo lectura</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

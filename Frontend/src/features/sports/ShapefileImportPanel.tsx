import { useRef, useState, type ChangeEvent } from 'react';
import {
  Download,
  Eye,
  EyeOff,
  FileUp,
  Focus,
  Layers,
  Pencil,
  Tag,
  Trash2,
} from 'lucide-react';
import {
  exportImportedToCsv,
  exportImportedToGeoJson,
  loadProjectCombinedLayer,
  parseShapefileFiles,
  type ImportedShapefileResult,
} from '../../shared/utils/shapefileImport';
import { exportImportedToShapefileZip } from '../../shared/utils/shapefileExport';

type ShapefileImportPanelProps = {
  importedLayer: ImportedShapefileResult | null;
  showLayer: boolean;
  showLabels: boolean;
  isEditing: boolean;
  onImport: (result: ImportedShapefileResult) => void;
  onToggleLayer: () => void;
  onToggleLabels: () => void;
  onToggleEdit: () => void;
  onZoomToLayer: () => void;
  onClear: () => void;
};

function triggerDownload(
  content: string | Uint8Array,
  filename: string,
  mime: string
) {
  const blobPart: BlobPart =
    content instanceof Uint8Array ? new Uint8Array(content) : content;
  const blob = new Blob([blobPart], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export default function ShapefileImportPanel({
  importedLayer,
  showLayer,
  showLabels,
  isEditing,
  onImport,
  onToggleLayer,
  onToggleLabels,
  onToggleEdit,
  onZoomToLayer,
  onClear,
}: ShapefileImportPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    setLoading(true);
    setError(null);
    try {
      const result = await parseShapefileFiles(files);
      onImport(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'No se pudo cargar el archivo Shapefile.'
      );
    } finally {
      setLoading(false);
      e.target.value = '';
    }
  };

  const handleLoadProjectCombined = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await loadProjectCombinedLayer();
      onImport(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'No se pudo cargar la tabla combinada.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="import-section" aria-label="Visor y editor local de tablas SIG">
      <h2>Visor y editor ArcGIS (.shp / tabla)</h2>
      <p className="import-desc">
        Carga un <code>.zip</code> de ArcGIS, archivos{' '}
        <code>.shp + .dbf + .prj</code>, un <code>.geojson</code>, o abre la
        tabla combinada preliminar. Esta capa es{' '}
        <strong>independiente de los filtros de sede/deporte</strong>, se edita
        solo en memoria del navegador y <strong>no modifica la BD</strong>:
        descarga CSV, GeoJSON o Shapefile (.zip) para conservar cambios.
      </p>

      <input
        ref={inputRef}
        type="file"
        multiple
        accept=".zip,.shp,.dbf,.shx,.prj,.cpg,.geojson,.json"
        onChange={handleFileChange}
        className="sr-only-input"
        aria-label="Seleccionar archivo Shapefile o GeoJSON"
      />

      <div className="import-btn-stack">
        <button
          type="button"
          className="btn-import-shp"
          disabled={loading}
          onClick={() => inputRef.current?.click()}
        >
          <FileUp size={15} />
          {loading ? 'Cargando capa…' : 'Cargar .zip, .shp o .geojson'}
        </button>

        <button
          type="button"
          className="btn-load-combined"
          disabled={loading}
          onClick={handleLoadProjectCombined}
        >
          <Layers size={15} />
          Cargar tabla preliminar conciliada (30 políg.)
        </button>
      </div>

      {error && (
        <p role="alert" className="import-error">
          {error}
        </p>
      )}

      {importedLayer && (
        <div className="import-summary">
          <div className="import-summary-title">
            <strong>{importedLayer.layerName}</strong>
            <span>
              {importedLayer.features.length} elemento(s) ·{' '}
              {importedLayer.columns.length} columna(s)
            </span>
          </div>

          {importedLayer.warnings.map((w) => (
            <p key={w} className="import-warning">
              {w}
            </p>
          ))}

          <div className="import-actions">
            <button
              type="button"
              className={showLayer ? 'btn-active-imported' : undefined}
              onClick={onToggleLayer}
            >
              {showLayer ? <Eye size={14} /> : <EyeOff size={14} />}
              {showLayer ? 'Ocultar' : 'Mostrar'}
            </button>
            <button
              type="button"
              className={showLabels ? 'btn-active-imported' : undefined}
              onClick={onToggleLabels}
            >
              <Tag size={14} />
              Etiquetas
            </button>
            <button
              type="button"
              className={isEditing ? 'btn-active-edit' : undefined}
              onClick={onToggleEdit}
            >
              <Pencil size={14} />
              {isEditing ? 'Editando' : 'Editar tabla'}
            </button>
            <button type="button" onClick={onZoomToLayer}>
              <Focus size={14} />
              Centrar
            </button>
            <button type="button" onClick={onClear}>
              <Trash2 size={14} />
              Quitar
            </button>
          </div>

          <div className="import-export-row">
            <button
              type="button"
              onClick={() =>
                triggerDownload(
                  exportImportedToCsv(importedLayer),
                  `${importedLayer.layerName}_editado.csv`,
                  'text/csv;charset=utf-8;'
                )
              }
            >
              <Download size={14} />
              Descargar CSV
            </button>
            <button
              type="button"
              onClick={() =>
                triggerDownload(
                  exportImportedToGeoJson(importedLayer),
                  `${importedLayer.layerName}_editado.geojson`,
                  'application/geo+json;charset=utf-8;'
                )
              }
            >
              <Download size={14} />
              Descargar GeoJSON
            </button>
            <button
              type="button"
              onClick={() => {
                setError(null);
                try {
                  const { bytes } = exportImportedToShapefileZip(importedLayer);
                  triggerDownload(
                    bytes,
                    `${importedLayer.layerName}_preliminar_shp.zip`,
                    'application/zip'
                  );
                } catch (err) {
                  setError(
                    err instanceof Error
                      ? err.message
                      : 'No se pudo generar el archivo Shapefile (.zip).'
                  );
                }
              }}
            >
              <Download size={14} />
              Descargar Shapefile (.zip)
            </button>
          </div>
        </div>
      )}
    </section>
  );
}

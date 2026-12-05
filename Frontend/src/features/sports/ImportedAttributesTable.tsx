import { useState, type FormEvent } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import type { SportsFeature } from './sports.types';
import { featureKey } from '../../shared/utils/filter';

type ImportedAttributesTableProps = {
  layerName: string;
  features: SportsFeature[];
  columns: string[];
  isEditing: boolean;
  selected?: SportsFeature | null;
  onSelect: (feature: SportsFeature) => void;
  onUpdateAttr: (featureId: string, column: string, value: string) => void;
  onAddColumn: (columnName: string) => void;
  onDeleteRow: (featureId: string) => void;
};

function formatCell(val: unknown): string {
  if (val === null || val === undefined || String(val).trim() === '') {
    return '—';
  }
  if (typeof val === 'boolean') return val ? 'Sí' : 'No';
  return String(val);
}

function rawInputValue(val: unknown): string {
  if (val === null || val === undefined) return '';
  return String(val);
}

export default function ImportedAttributesTable({
  layerName,
  features,
  columns,
  isEditing,
  selected,
  onSelect,
  onUpdateAttr,
  onAddColumn,
  onDeleteRow,
}: ImportedAttributesTableProps) {
  const [newColName, setNewColName] = useState('');
  const [colError, setColError] = useState<string | null>(null);
  const selectedKey = selected ? featureKey(selected) : null;

  const handleAddField = (e: FormEvent) => {
    e.preventDefault();
    setColError(null);
    try {
      onAddColumn(newColName);
      setNewColName('');
    } catch (err) {
      setColError(
        err instanceof Error ? err.message : 'No se pudo agregar la columna.'
      );
    }
  };

  return (
    <div className="table-wrap imported-table-wrap">
      {isEditing && (
        <div className="edit-toolbar">
          <span className="edit-mode-pill">
            Edición en memoria · descarga CSV/GeoJSON para conservar los cambios
          </span>
          <form className="add-col-form" onSubmit={handleAddField}>
            <input
              type="text"
              value={newColName}
              maxLength={20}
              onChange={(e) => setNewColName(e.target.value)}
              placeholder="Nuevo campo (ej. CAPACIDAD)"
              aria-label="Nombre de nueva columna"
            />
            <button type="submit">
              <Plus size={14} /> Agregar campo
            </button>
          </form>
          {colError && <span className="col-error">{colError}</span>}
        </div>
      )}
      <table className="data-table">
        <caption className="sr-only">
          Tabla de atributos de capa local: {layerName} · {features.length}{' '}
          registro(s) (solo en navegador, no guardado en BD)
        </caption>
        <thead>
          <tr>
            <th scope="col">Ubicación</th>
            {columns.map((col) => (
              <th key={col} scope="col">
                {col}
              </th>
            ))}
            {isEditing && <th scope="col">Acción</th>}
          </tr>
        </thead>
        <tbody>
          {features.length === 0 ? (
            <tr>
              <td colSpan={columns.length + (isEditing ? 2 : 1)} className="empty-cell">
                No quedan registros en esta tabla local.
              </td>
            </tr>
          ) : (
            features.map((f) => {
              const key = featureKey(f);
              const isSelected = selectedKey === key;
              const attrs = f.properties.imported_attributes || {};
              const rowId = String(f.id || key);
              return (
                <tr
                  key={key}
                  className={isSelected ? 'is-selected' : undefined}
                >
                  <td>
                    <button
                      type="button"
                      className="row-title"
                      onClick={() => onSelect(f)}
                    >
                      {f.properties.nombre || f.properties.codigo}
                    </button>
                  </td>
                  {columns.map((col) => (
                    <td key={col}>
                      {isEditing ? (
                        <input
                          type="text"
                          className="table-cell-input"
                          value={rawInputValue(attrs[col])}
                          aria-label={`${col} de ${f.properties.nombre || f.properties.codigo}`}
                          onChange={(e) => onUpdateAttr(rowId, col, e.target.value)}
                        />
                      ) : (
                        formatCell(attrs[col])
                      )}
                    </td>
                  ))}
                  {isEditing && (
                    <td>
                      <button
                        type="button"
                        className="btn-delete-row"
                        title="Quitar fila de esta tabla temporal"
                        onClick={() => onDeleteRow(rowId)}
                      >
                        <Trash2 size={13} />
                      </button>
                    </td>
                  )}
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );
}

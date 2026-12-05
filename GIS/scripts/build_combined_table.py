"""Adaptador retrocompatible hacia la fuente canónica única (`sync_canonical.py`).

Mantiene la interfaz CLI y las funciones públicas de `build_combined_table.py`,
pero delega toda la construcción de registros y exportaciones ArcGIS a
`sync_canonical.py` para garantizar que la aplicación web y ArcGIS utilicen
exactamente el mismo inventario canónico sin divergencias.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sync_canonical import (
    COMBINED_DBF_COLUMNS as COLUMNS,
    PRELIM_DIR,
    TABLA_DIR as OUT_DIR,
    _dbf_row_for_combined,
    _dbf_row_for_layer,
    _write_layer_exports,
    build_canonical_bundle,
    sync_all,
)


def build_combined_dataset() -> tuple[list[dict], dict, list[dict], dict, list[dict], dict]:
    """Devuelve las tablas y colecciones GeoJSON derivadas directamente de la fuente canónica."""
    bundle = build_canonical_bundle()
    facilities = bundle["facilities"]
    osm_only = bundle["osm_only"]
    inventory_rows = bundle["inventory_rows"]

    rows = [_dbf_row_for_combined(f) for f in facilities]
    geojson = {
        "type": "FeatureCollection",
        "name": "campos_deportivos_combinados_preliminar",
        "crs": "EPSG:4326",
        "status": "PRELIMINAR_NO_CONFIRMADO",
        "copyright": "Digitalización preliminar Grupo 18 + OpenStreetMap contributors (ODbL)",
        "features": [
            {"type": "Feature", "id": row["CODIGO"], "properties": row, "geometry": feat["geometry"]}
            for row, feat in zip(rows, facilities)
        ],
    }
    reconciled_geojson = {
        "type": "FeatureCollection",
        "name": "inventario_trabajo_conciliado",
        "crs": "EPSG:4326",
        "status": "PRELIMINAR_NO_CONFIRMADO",
        "copyright": "Digitalización preliminar Grupo 18 + OpenStreetMap contributors (ODbL)",
        "features": [
            {"type": "Feature", "id": row["CODIGO"], "properties": row, "geometry": feat["geometry"]}
            for row, feat in zip(inventory_rows, facilities)
        ],
    }
    osm_only_rows = [f["properties"] for f in osm_only]
    osm_only_geojson = {
        "type": "FeatureCollection",
        "name": "inventario_trabajo_osm_only",
        "crs": "EPSG:4326",
        "status": "PRELIMINAR_NO_CONFIRMADO",
        "copyright": "OpenStreetMap contributors (ODbL)",
        "features": osm_only,
    }
    return (
        rows,
        geojson,
        inventory_rows,
        reconciled_geojson,
        osm_only_rows,
        osm_only_geojson,
    )


def export_preliminary_layer_packages(
    reconciled_features: list[dict],
    osm_only_rows: list[dict],
    osm_only_geojson: dict,
    prelim_dir: Path,
) -> dict:
    """Exporta capas preliminares separadas (áreas, edificios, límites y solo-OSM) desde la fuente canónica."""
    import zipfile
    from sync_canonical import LAYER_DBF_COLUMNS

    bundle = build_canonical_bundle()
    facilities = bundle["facilities"]
    boundaries = bundle["boundaries"]
    area_feats = [f for f in facilities if f["properties"]["entity_type"] == "area"]
    edif_feats = [f for f in facilities if f["properties"]["entity_type"] == "edificio"]

    area_files = _write_layer_exports(
        prelim_dir,
        "areas_preliminar",
        LAYER_DBF_COLUMNS["area"],
        [_dbf_row_for_layer("area", f) for f in area_feats],
        [f["geometry"] for f in area_feats],
        "PRELIMINAR_NO_CONFIRMADO",
    )
    edif_files = _write_layer_exports(
        prelim_dir,
        "edificios_preliminar",
        LAYER_DBF_COLUMNS["edificio"],
        [_dbf_row_for_layer("edificio", f) for f in edif_feats],
        [f["geometry"] for f in edif_feats],
        "PRELIMINAR_NO_CONFIRMADO",
    )
    bnd_files = _write_layer_exports(
        prelim_dir,
        "limites_universitarios_ref",
        LAYER_DBF_COLUMNS["limites_universitarios"],
        [_dbf_row_for_layer("limites_universitarios", b) for b in boundaries],
        [b["geometry"] for b in boundaries],
        "REFERENCIAL_OSM_NO_OFICIAL",
    )
    osm_files = _write_layer_exports(
        prelim_dir,
        "areas_osm_only_preliminar",
        LAYER_DBF_COLUMNS["area"],
        osm_only_rows,
        [f["geometry"] for f in osm_only_geojson["features"]],
        "PRELIMINAR_NO_CONFIRMADO_OSM_ONLY",
    )

    zip_path = prelim_dir / "paquete_arcgis_preliminar_uagrm_g18.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in sorted(set(area_files + edif_files + bnd_files)):
            zf.write(prelim_dir / fname, arcname=fname)
    (prelim_dir / "paquete_preliminar_uagrm_g18.zip").write_bytes(zip_path.read_bytes())

    return {
        "dir": str(prelim_dir.as_posix()),
        "zip": str(zip_path.as_posix()),
        "counts": {
            "reconciled_unique_total": len(facilities),
            "areas_preliminar": len(area_feats),
            "edificios_preliminar": len(edif_feats),
            "puntos_interes_preliminar": 0,
            "vias_preliminar": 0,
            "limites_universitarios_ref": len(boundaries),
            "areas_osm_only_preliminar": len(osm_only_rows),
            "confirmed": 0,
        },
        "osm_files": osm_files,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenera la fuente canónica, la tabla combinada y los paquetes ArcGIS preliminares."
    )
    parser.add_argument(
        "--with-shp",
        action="store_true",
        help="Generar además Shapefiles y paquetes ZIP (comportamiento estándar vía sync_canonical.py).",
    )
    parser.parse_args()
    result = sync_all(dataset="conciliado")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

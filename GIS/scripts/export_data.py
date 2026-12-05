"""Exportación académica separada por capa (area, edificio, punto_interes, via) en GeoJSON, CSV y Shapefile (EPSG:4326)."""

import argparse
import csv
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from common import (
    BOUNDARIES_RAW,
    CODE_RE,
    PROCESSED_DIR,
    RAW,
    REVIEW_MANIFEST,
    ROOT,
    VALID_ENTITY_TYPES,
    collection,
    digest,
    issues,
    read,
    write,
)

LAYER_SPECS = {
    "area": {
        "filename": "areas",
        "geom_type": "MultiPolygon",
        "fields": [
            "CODIGO",
            "TIPO",
            "NOMBRE",
            "SEDE",
            "UNIDAD",
            "MATERIAL",
            "CAPACIDAD",
            "ACCESO",
            "AREA_M2",
            "NOTA",
            "VERIFICADO",
            "GRUPO",
        ],
    },
    "edificio": {
        "filename": "edificios",
        "geom_type": "MultiPolygon",
        "fields": [
            "CODIGO",
            "NOMBRE",
            "ALIAS",
            "SEDE",
            "USO",
            "PISOS",
            "ASCENSOR",
            "AREA_M2",
            "DESCRIP",
            "GRUPO",
        ],
    },
    "punto_interes": {
        "filename": "puntos_interes",
        "geom_type": "Point",
        "fields": [
            "CODIGO",
            "TIPO",
            "NOMBRE",
            "EDIFICIO",
            "SEDE",
            "PISO",
            "ACCESIBLE",
            "NOTA",
            "EXT_AGENTE",
            "EXT_KG",
            "EXT_VENCE",
            "VERIFICADO",
            "GRUPO",
        ],
    },
    "via": {
        "filename": "vias",
        "geom_type": "LineString",
        "fields": [
            "CODIGO",
            "TIPO",
            "NOMBRE",
            "SEDE",
            "SUPERFICIE",
            "TECHADO",
            "ACCESIBLE",
            "LONGITUD",
            "VERIFICADO",
            "GRUPO",
        ],
    },
}


def _bool_sn(value):
    if value is None:
        return None
    return "S" if bool(value) else "N"


def _row_for_layer(layer: str, feature: dict) -> dict:
    p = feature["properties"]
    n = p.get("_normalized", {})
    rev = p.get("_review", {})

    codigo = n.get("codigo") or rev.get("codigo")
    sede = n.get("sede") or rev.get("sede")
    if not codigo or not CODE_RE.fullmatch(codigo):
        raise ValueError(f"Código común obligatorio y válido en capa {layer}")
    if not sede or not CODE_RE.fullmatch(sede):
        raise ValueError(f"Código de sede obligatorio y válido en capa {layer}")

    nombre = n.get("nombre") or rev.get("nombre") or p.get("name")
    tipo = n.get("tipo_propuesto") or rev.get("tipo")
    verificado = rev.get("verified_at")
    nota = n.get("nota") or rev.get("notes")

    if layer == "area":
        if not tipo:
            raise ValueError(f"TIPO obligatorio en capa area ({codigo})")
        return {
            "CODIGO": codigo,
            "TIPO": tipo,
            "NOMBRE": nombre,
            "SEDE": sede,
            "UNIDAD": n.get("unidad"),
            "MATERIAL": n.get("material"),
            "CAPACIDAD": n.get("capacidad"),
            "ACCESO": n.get("acceso"),
            "AREA_M2": n.get("area_m2"),
            "NOTA": nota,
            "VERIFICADO": verificado,
            "GRUPO": 18,
        }
    if layer == "edificio":
        return {
            "CODIGO": codigo,
            "NOMBRE": nombre,
            "ALIAS": ";".join(n.get("alias", [])) if isinstance(n.get("alias"), list) else n.get("alias"),
            "SEDE": sede,
            "USO": n.get("uso") or "deportivo",
            "PISOS": n.get("pisos"),
            "ASCENSOR": _bool_sn(n.get("ascensor")),
            "AREA_M2": n.get("area_m2"),
            "DESCRIP": nota,
            "GRUPO": 18,
        }
    if layer == "punto_interes":
        if not tipo:
            raise ValueError(f"TIPO obligatorio en capa punto_interes ({codigo})")
        return {
            "CODIGO": codigo,
            "TIPO": tipo,
            "NOMBRE": nombre,
            "EDIFICIO": n.get("edificio"),
            "SEDE": sede,
            "PISO": n.get("piso"),
            "ACCESIBLE": _bool_sn(n.get("accesible")),
            "NOTA": nota,
            "EXT_AGENTE": n.get("extintor_agente"),
            "EXT_KG": n.get("extintor_kg"),
            "EXT_VENCE": n.get("extintor_vence"),
            "VERIFICADO": verificado,
            "GRUPO": 18,
        }
    if layer == "via":
        if not tipo:
            raise ValueError(f"TIPO obligatorio en capa via ({codigo})")
        return {
            "CODIGO": codigo,
            "TIPO": tipo,
            "NOMBRE": nombre,
            "SEDE": sede,
            "SUPERFICIE": n.get("material"),
            "TECHADO": _bool_sn(n.get("techado")),
            "ACCESIBLE": _bool_sn(n.get("accesible")),
            "LONGITUD": n.get("longitud_m"),
            "VERIFICADO": verificado,
            "GRUPO": 18,
        }
    raise ValueError(f"Capa no soportada: {layer}")


def _validate_confirmed_features(features: list):
    for f in features:
        rev = f.get("properties", {}).get("_review", {})
        if rev.get("status") != "confirmado" or not rev.get("evidence"):
            raise ValueError(
                "Exportación académica requiere pertenencia confirmada y evidencia documentada"
            )
        errs = issues(f, allow_survey_id=True)
        if errs:
            raise ValueError(f"Geometría/feature inválido en exportación: {'; '.join(errs)}")


def _export_boundaries_layer(
    boundaries_path: Path,
    target: Path,
    selected_formats: list[str],
    official: bool = False,
) -> tuple[list[str], int]:
    from pyproj import Geod
    from shapely.geometry import shape

    data = read(boundaries_path)
    feats = data.get("features", [])
    if not feats:
        return [], 0

    fields = ["CODIGO", "NOMBRE", "SEDE", "OFICIAL", "ESTADO", "AREA_M2", "FUENTE", "OSM_ID", "GRUPO"]
    assert all(len(c) <= 10 for c in fields)

    geod = Geod(ellps="WGS84")
    rows = []
    geoms = []
    name_to_sede = {
        "Campus Universitario Universidad Autónoma Gabriel René Moreno": "CAMPUS",
        "Ciudadela Universitaria UAGRM": "CU",
        "UAGRM El Vallecito": "VALLECITO",
    }
    for idx, feat in enumerate(feats):
        p = feat.get("properties", {})
        osm_id = str(feat.get("id") or p.get("@id") or "")
        nombre = str(p.get("name") or p.get("nombre") or osm_id or f"Sede {idx + 1}")
        sede = p.get("codigo") or p.get("sede") or name_to_sede.get(nombre) or f"SEDE-{idx + 1}"
        geom = feat["geometry"]
        if geom.get("type") == "Polygon":
            geom = {"type": "MultiPolygon", "coordinates": [geom["coordinates"]]}
        area_m2, _ = geod.geometry_area_perimeter(shape(geom))
        rows.append(
            {
                "CODIGO": sede,
                "NOMBRE": nombre,
                "SEDE": sede,
                "OFICIAL": "S" if official else "N",
                "ESTADO": "OFICIAL" if official else "REF_OSM",
                "AREA_M2": round(abs(float(area_m2)), 2),
                "FUENTE": "OFICIAL_UAGRM" if official else "OSM_ODBL",
                "OSM_ID": osm_id,
                "GRUPO": 18,
            }
        )
        geoms.append(geom)

    stem = "limites_universitarios" if official else "limites_universitarios_ref"
    files = []
    if "geojson" in selected_formats:
        out_gj = target / f"{stem}.geojson"
        write(
            out_gj,
            {
                "type": "FeatureCollection",
                "name": stem,
                "crs": "EPSG:4326",
                "features": [
                    {"type": "Feature", "id": r["CODIGO"], "properties": r, "geometry": g}
                    for r, g in zip(rows, geoms)
                ],
            },
        )
        files.append(out_gj.name)
    if "csv" in selected_formats:
        out_csv = target / f"{stem}.csv"
        with out_csv.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        files.append(out_csv.name)
    if "shapefile" in selected_formats:
        import geopandas as gpd

        out_shp = target / f"{stem}.shp"
        gdf = gpd.GeoDataFrame(rows, geometry=[shape(g) for g in geoms], crs="EPSG:4326")
        gdf.to_file(out_shp, engine="pyogrio", encoding="UTF-8")
        for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg"):
            if (target / f"{stem}{ext}").exists():
                files.append(f"{stem}{ext}")
    return files, len(rows)


def export(
    data,
    target,
    fmt="all",
    layer="all",
    *,
    boundaries_path: Path | None = None,
    boundaries_official: bool = False,
    with_zip: bool = False,
):
    features = data.get("features", [])
    if not features:
        raise ValueError(
            "No existen instalaciones confirmadas con evidencia; no se declara una exportación vacía como entrega completa."
        )
    _validate_confirmed_features(features)

    # Verify all shapefile column names respect the 10-char DBF limit
    for spec in LAYER_SPECS.values():
        assert all(len(col) <= 10 for col in spec["fields"])

    selected_layers = (
        sorted(VALID_ENTITY_TYPES) if layer == "all" else [layer]
    )
    selected_formats = (
        ["geojson", "csv", "shapefile"] if fmt == "all" else [fmt]
    )

    by_layer = {k: [] for k in VALID_ENTITY_TYPES}
    for f in features:
        p = f["properties"]
        et = p.get("_normalized", {}).get("entity_type") or p.get("_review", {}).get("entity_type") or "area"
        if et not in VALID_ENTITY_TYPES:
            raise ValueError(f"Tipo de entidad inválido: {et}")
        by_layer[et].append(f)

    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    exported_files = []
    exported_counts = {}

    for lyr in selected_layers:
        lyr_features = by_layer[lyr]
        if not lyr_features:
            exported_counts[lyr] = 0
            continue
        spec = LAYER_SPECS[lyr]
        expected_geom = spec["geom_type"]
        rows = []
        for f in lyr_features:
            if f["geometry"]["type"] != expected_geom:
                raise ValueError(
                    f"Capa {lyr} requiere geometría {expected_geom} (recibido: {f['geometry']['type']})"
                )
            rows.append(_row_for_layer(lyr, f))

        base = spec["filename"]
        exported_counts[lyr] = len(lyr_features)

        if "geojson" in selected_formats:
            out_gj = target / f"{base}.geojson"
            write(out_gj, collection(lyr_features, data))
            exported_files.append(str(out_gj.name))

        if "csv" in selected_formats:
            out_csv = target / f"{base}.csv"
            with out_csv.open("w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=spec["fields"])
                w.writeheader()
                w.writerows(rows)
            exported_files.append(str(out_csv.name))

        if "shapefile" in selected_formats:
            import geopandas as gpd
            from shapely.geometry import shape

            out_shp = target / f"{base}.shp"
            gdf = gpd.GeoDataFrame(
                rows,
                geometry=[shape(f["geometry"]) for f in lyr_features],
                crs="EPSG:4326",
            )
            gdf.to_file(out_shp, engine="pyogrio", encoding="UTF-8")
            for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg"):
                if (target / f"{base}{ext}").exists():
                    exported_files.append(f"{base}{ext}")

    if not any(exported_counts.values()):
        raise ValueError(
            f"No hay elementos confirmados para la capa solicitada ({layer})."
        )

    if boundaries_path is not None and Path(boundaries_path).exists():
        bnd_files, bnd_count = _export_boundaries_layer(
            Path(boundaries_path), target, selected_formats, official=boundaries_official
        )
        exported_files.extend(bnd_files)
        exported_counts["limites_universitarios"] = bnd_count

    canonical_confirmed_payload = json.dumps(
        sorted(
            [
                {
                    "id": f.get("id") or f.get("properties", {}).get("@id"),
                    "codigo": f.get("properties", {}).get("_normalized", {}).get("codigo"),
                    "entity_type": f.get("properties", {}).get("_normalized", {}).get("entity_type")
                    or f.get("properties", {}).get("_review", {}).get("entity_type"),
                    "status": f.get("properties", {}).get("_review", {}).get("status"),
                    "evidence": f.get("properties", {}).get("_review", {}).get("evidence"),
                    "verified_at": f.get("properties", {}).get("_review", {}).get("verified_at"),
                    "geometry": f.get("geometry"),
                }
                for f in features
            ],
            key=lambda x: str(x.get("codigo") or x.get("id") or ""),
        ),
        sort_keys=True,
        ensure_ascii=False,
    ).encode("utf-8")
    confirmed_fingerprint = hashlib.sha256(canonical_confirmed_payload).hexdigest()
    all_osm = all(
        (f.get("properties", {}).get("_review", {}).get("source_type") != "manual_survey")
        for f in features
    )

    provenance = {
        "status": "definitivo",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "crs": "EPSG:4326",
        "dataset_variant": "osm" if all_osm else "conciliado",
        "confirmed_total": len(features),
        "source_sha256": digest(RAW) if RAW.exists() else None,
        "manifest_sha256": digest(REVIEW_MANIFEST) if REVIEW_MANIFEST.exists() else None,
        "confirmed_fingerprint_sha256": confirmed_fingerprint,
        "copyright": data.get("copyright", "OpenStreetMap contributors, ODbL"),
        "counts_by_layer": exported_counts,
        "files": sorted(set(exported_files)),
        "records": [
            {
                "record_id": f["properties"].get("@id"),
                "entity_type": f["properties"].get("_normalized", {}).get("entity_type")
                or f["properties"].get("_review", {}).get("entity_type"),
                "codigo": f["properties"].get("_normalized", {}).get("codigo"),
                "review": f["properties"].get("_review"),
            }
            for f in features
        ],
    }
    write(target / "export_provenance.json", provenance)

    if with_zip:
        zip_path = target / "paquete_arcgis_definitivo_uagrm_g18.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fname in sorted(set(exported_files + ["export_provenance.json"])):
                fpath = target / fname
                if fpath.exists():
                    zf.write(fpath, arcname=fname)
        provenance["zip"] = zip_path.name
        write(target / "export_provenance.json", provenance)

    return provenance


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Exportación académica definitiva separada por capa (GeoJSON, CSV, Shapefile EPSG:4326 y ZIP)."
    )
    p.add_argument(
        "--input",
        type=Path,
        default=PROCESSED_DIR / "transformed_confirmed.geojson",
    )
    p.add_argument(
        "--layer",
        choices=["all", "area", "edificio", "punto_interes", "via"],
        default="all",
    )
    p.add_argument(
        "--format",
        choices=["all", "geojson", "csv", "shapefile"],
        default="all",
    )
    p.add_argument(
        "--output",
        type=Path,
        default=ROOT / "cartography/exports",
    )
    p.add_argument(
        "--boundaries",
        type=Path,
        default=BOUNDARIES_RAW,
        help="Opcional: exportar también capa de límites universitarios.",
    )
    p.add_argument(
        "--boundaries-official",
        action="store_true",
        help="Marcar límites como oficiales (por defecto son referenciales OSM).",
    )
    p.add_argument(
        "--with-zip",
        action="store_true",
        help="Empaquetar todas las capas exportadas en paquete_arcgis_definitivo_uagrm_g18.zip.",
    )
    a = p.parse_args()
    input_path = a.input
    if not input_path.exists() and input_path == PROCESSED_DIR / "transformed_confirmed.geojson":
        input_path = PROCESSED_DIR / "confirmed.geojson"
    try:
        result = export(
            read(input_path),
            a.output,
            a.format,
            a.layer,
            boundaries_path=a.boundaries if a.boundaries and a.boundaries.exists() else None,
            boundaries_official=a.boundaries_official,
            with_zip=a.with_zip,
        )
        print(json.dumps(result, ensure_ascii=False))
    except ValueError as exc:
        print(
            json.dumps(
                {
                    "status": "blocked_no_confirmed_data",
                    "message": str(exc),
                },
                ensure_ascii=False,
            )
        )
        raise SystemExit(1)

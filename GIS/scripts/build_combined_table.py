"""Genera una tabla consolidada (CSV + GeoJSON) estilo ArcGIS combinando los 15 polígonos
digitalizados en Google Earth Pro con los atributos y candidatos espaciales de OpenStreetMap.

No modifica archivos raw ni review_manifest.json, ni confirma pertenencia automáticamente.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent

DIGITIZED_GEOJSON = ROOT / "data/review/digitized/campus_modulos_15.geojson"
DIGITIZED_CSV = ROOT / "data/review/digitized/campus_modulos_15_resumen.csv"
RECONCILIATION_JSON = ROOT / "data/review/digitized/osm_reconciliation_report.json"
OSM_CANDIDATES_GEOJSON = ROOT / "data/review/qgis_work/spatial_candidates_work.geojson"

OUT_DIR = ROOT / "cartography/tabla_campos_deportivos"
FRONTEND_PUBLIC_DATA = REPO_ROOT / "Frontend/public/data"

COLUMNS = [
    "CODIGO",
    "NOMBRE",
    "SEDE",
    "ENTIDAD",
    "CATEGORIA",
    "DEPORTE",
    "MATERIAL",
    "AREA_M2",
    "LON",
    "LAT",
    "ORIGEN",
    "OSM_ID",
    "REL_OSM",
    "ESTADO",
    "ARCHIVO",
    "NOTA",
]

SURFACE_TO_MATERIAL = {
    "grass": "cesped_natural",
    "artificial_turf": "cesped_sintetico",
    "concrete": "cemento",
    "asphalt": "pavimento",
    "dirt": "tierra",
    "gravel": "ripio",
}

BOUNDARY_TO_SEDE = {
    "Campus Universitario Universidad Autónoma Gabriel René Moreno": "CAMPUS",
    "Ciudadela Universitaria UAGRM": "CU",
    "UAGRM El Vallecito": "VALLECITO",
}


def _to_multipolygon(geometry: dict) -> dict:
    gtype = geometry.get("type")
    if gtype == "MultiPolygon":
        return geometry
    if gtype == "Polygon":
        return {"type": "MultiPolygon", "coordinates": [geometry["coordinates"]]}
    raise ValueError(f"Se esperaba Polygon o MultiPolygon, recibido: {gtype}")


def _polygon_centroid(geometry: dict) -> tuple[float | None, float | None]:
    mp = _to_multipolygon(geometry)
    rings = mp.get("coordinates", [])
    if not rings or not rings[0] or not rings[0][0]:
        return None, None
    ring = rings[0][0]
    area2 = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(len(ring) - 1):
        x0, y0 = ring[i][0], ring[i][1]
        x1, y1 = ring[i + 1][0], ring[i + 1][1]
        cross = x0 * y1 - x1 * y0
        area2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(area2) < 1e-14:
        xs = [pt[0] for pt in ring]
        ys = [pt[1] for pt in ring]
        return round(sum(xs) / len(xs), 7), round(sum(ys) / len(ys), 7)
    factor = 1.0 / (3.0 * area2)
    return round(cx * factor, 7), round(cy * factor, 7)


def _derive_osm_category(props: dict) -> str:
    leisure = props.get("leisure")
    sport = (props.get("sport") or "").lower()
    if leisure == "swimming_pool":
        return "PISCINA"
    if leisure == "sports_centre":
        return "CENTRO_DEPORTIVO"
    if leisure == "track":
        return "PISTA_ATLETISMO"
    if sport == "soccer":
        return "CANCHA_FUTBOL"
    if ";" in sport or sport == "multi":
        return "CANCHA_MULTIPLE"
    return "DEPORTIVO"


def _derive_osm_name(props: dict, osm_id: str) -> str:
    if props.get("name"):
        return str(props["name"]).strip()
    cat = _derive_osm_category(props).replace("_", " ").title()
    return f"{cat} OSM ({osm_id})"


def build_combined_dataset() -> tuple[list[dict], dict]:
    with DIGITIZED_GEOJSON.open(encoding="utf-8") as fh:
        dig_fc = json.load(fh)

    with DIGITIZED_CSV.open(encoding="utf-8-sig") as fh:
        dig_summary = {row["codigo"]: row for row in csv.DictReader(fh)}

    with RECONCILIATION_JSON.open(encoding="utf-8") as fh:
        rec_data = json.load(fh)
        rec_by_code = {r["codigo"]: r for r in rec_data.get("records", [])}

    with OSM_CANDIDATES_GEOJSON.open(encoding="utf-8") as fh:
        osm_fc = json.load(fh)
    osm_by_id = {f["properties"]["osm_id"]: f for f in osm_fc.get("features", [])}

    rows: list[dict] = []
    features: list[dict] = []
    matched_osm_ids: set[str] = set()

    # 1. Los 15 polígonos digitalizados enriquecidos con atributos OSM coincidentes
    for feat in dig_fc.get("features", []):
        p = feat.get("properties", {})
        codigo = p["codigo"]
        summary = dig_summary.get(codigo, {})
        rec = rec_by_code.get(codigo, {})
        best = rec.get("best_match") or {}

        osm_match = summary.get("osm_match") or ""
        if osm_match:
            matched_osm_ids.add(osm_match)
        osm_feat = osm_by_id.get(osm_match) if osm_match else None
        osm_props = (osm_feat or {}).get("properties", {})

        sports = list(p.get("sports") or [])
        if osm_props.get("sport"):
            for sp in str(osm_props["sport"]).split(";"):
                sp_clean = sp.strip()
                if sp_clean and sp_clean not in sports:
                    sports.append(sp_clean)

        material = p.get("material") or SURFACE_TO_MATERIAL.get(
            osm_props.get("surface") or "", ""
        )
        rel_osm = best.get("relationship") or ("sin_coincidencia" if not osm_match else "coincide")

        nota_parts = []
        if osm_props.get("name"):
            nota_parts.append(f"OSM: {osm_props['name']}")
        if osm_props.get("operator"):
            nota_parts.append(f"Operador OSM: {osm_props['operator']}")
        if not nota_parts:
            nota_parts.append("Digitalizado en Google Earth Pro; pendiente de verificación")

        area_val = summary.get("area_m2") or rec.get("digitized_area_m2")
        lon_val = summary.get("centroid_lon")
        lat_val = summary.get("centroid_lat")

        row = {
            "CODIGO": codigo,
            "NOMBRE": p.get("nombre") or summary.get("nombre") or codigo,
            "SEDE": p.get("sede") or summary.get("sede") or "",
            "ENTIDAD": p.get("entity_type") or summary.get("entity_type") or "area",
            "CATEGORIA": p.get("tipo") or summary.get("tipo") or "EDIFICIO_DEPORTIVO",
            "DEPORTE": ";".join(sports),
            "MATERIAL": material or "",
            "AREA_M2": float(area_val) if area_val not in (None, "") else None,
            "LON": float(lon_val) if lon_val not in (None, "") else None,
            "LAT": float(lat_val) if lat_val not in (None, "") else None,
            "ORIGEN": "Google Earth + OSM" if osm_match else "Google Earth",
            "OSM_ID": osm_match,
            "REL_OSM": rel_osm,
            "ESTADO": p.get("status") or "pendiente",
            "ARCHIVO": p.get("archivo_origen") or summary.get("archivo") or "",
            "NOTA": " | ".join(nota_parts),
        }
        rows.append(row)
        features.append(
            {
                "type": "Feature",
                "id": codigo,
                "properties": row,
                "geometry": _to_multipolygon(feat["geometry"]),
            }
        )

    # 2. Candidatos poligonales OSM adicionales no cubiertos por los 15 digitalizados
    osm_seq_by_sede: dict[str, int] = {}
    for feat in osm_fc.get("features", []):
        osm_props = feat.get("properties", {})
        osm_id = osm_props.get("osm_id", "")
        if osm_id in matched_osm_ids:
            continue
        if feat.get("geometry", {}).get("type") not in {"Polygon", "MultiPolygon"}:
            continue

        sede = BOUNDARY_TO_SEDE.get(osm_props.get("boundary_ref") or "", "EXT")
        osm_seq_by_sede[sede] = osm_seq_by_sede.get(sede, 0) + 1
        codigo = f"OSM-{sede}-{osm_seq_by_sede[sede]:02d}"
        lon, lat = _polygon_centroid(feat["geometry"])
        material = SURFACE_TO_MATERIAL.get(osm_props.get("surface") or "", "")
        spatial_rel = osm_props.get("spatial_rel") or ""
        dist = osm_props.get("distance_m")
        rel_note = (
            f"{spatial_rel} ({dist} m)" if dist not in (None, 0, 0.0) else spatial_rel
        )

        row = {
            "CODIGO": codigo,
            "NOMBRE": _derive_osm_name(osm_props, osm_id),
            "SEDE": sede,
            "ENTIDAD": "area",
            "CATEGORIA": _derive_osm_category(osm_props),
            "DEPORTE": osm_props.get("sport") or "",
            "MATERIAL": material,
            "AREA_M2": osm_props.get("area_m2_preliminar"),
            "LON": lon,
            "LAT": lat,
            "ORIGEN": "OSM candidato",
            "OSM_ID": osm_id,
            "REL_OSM": rel_note,
            "ESTADO": "pendiente",
            "ARCHIVO": Path(osm_props.get("source_file") or "").name,
            "NOTA": "Candidato espacial OSM; requiere confirmar si pertenece a UAGRM",
        }
        rows.append(row)
        features.append(
            {
                "type": "Feature",
                "id": codigo,
                "properties": row,
                "geometry": _to_multipolygon(feat["geometry"]),
            }
        )

    geojson = {
        "type": "FeatureCollection",
        "name": "campos_deportivos_combinados",
        "crs": "EPSG:4326",
        "copyright": "Digitalización Grupo 18 + OpenStreetMap contributors (ODbL)",
        "features": features,
    }
    return rows, geojson


def main() -> None:
    rows, geojson = build_combined_dataset()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FRONTEND_PUBLIC_DATA.mkdir(parents=True, exist_ok=True)

    csv_path = OUT_DIR / "campos_deportivos_combinados.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    gj_text = json.dumps(geojson, ensure_ascii=False, indent=2)
    gj_out = OUT_DIR / "campos_deportivos_combinados.geojson"
    gj_out.write_text(gj_text, encoding="utf-8")

    gj_public = FRONTEND_PUBLIC_DATA / "campos_deportivos_combinados.geojson"
    gj_public.write_text(gj_text, encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "ok",
                "total_rows": len(rows),
                "csv": str(csv_path.relative_to(REPO_ROOT)),
                "geojson": str(gj_out.relative_to(REPO_ROOT)),
                "frontend_public": str(gj_public.relative_to(REPO_ROOT)),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

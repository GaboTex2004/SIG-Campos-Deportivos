"""Genera una tabla cartográfica limpia (CSV + GeoJSON) estilo ArcGIS combinando
los 15 polígonos digitalizados con los datos de OpenStreetMap, omitiendo columnas
técnicas internas y usando nombres coherentes para etiquetas y leyenda.
"""

from __future__ import annotations

import argparse
import csv
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent

DIGITIZED_GEOJSON = ROOT / "data/review/digitized/campus_modulos_15.geojson"
DIGITIZED_CSV = ROOT / "data/review/digitized/campus_modulos_15_resumen.csv"
RECONCILIATION_JSON = ROOT / "data/review/digitized/osm_reconciliation_report.json"
OSM_CANDIDATES_GEOJSON = ROOT / "data/review/qgis_work/spatial_candidates_work.geojson"

OUT_DIR = ROOT / "cartography/tabla_campos_deportivos"
FRONTEND_PUBLIC_DATA = REPO_ROOT / "Frontend/public/data"

# Columnas estrictamente SIG (<= 10 caracteres para compatibilidad directa con .dbf de ArcGIS)
COLUMNS = [
    "CODIGO",
    "NOMBRE",
    "TIPO",
    "DEPORTE",
    "SUPERFICIE",
    "SEDE",
    "UBICACION",
    "AREA_M2",
]

SURFACE_LABELS = {
    "grass": "Césped natural",
    "artificial_turf": "Césped sintético",
    "concrete": "Cemento",
    "asphalt": "Pavimento",
    "dirt": "Tierra",
    "gravel": "Ripio",
}

SEDE_LABELS = {
    "CAMPUS": "Campus Universitario",
    "CU": "Ciudadela Universitaria",
    "VALLECITO": "El Vallecito",
}

BOUNDARY_TO_SEDE = {
    "Campus Universitario Universidad Autónoma Gabriel René Moreno": "CAMPUS",
    "Ciudadela Universitaria UAGRM": "CU",
    "UAGRM El Vallecito": "VALLECITO",
}

# Reajuste cartográfico coherente para las 15 instalaciones digitalizadas
DIGITIZED_PROFILES: dict[str, dict[str, str]] = {
    "CAMPUS-CANCHA01": {
        "nombre": "Cancha de Fútbol Campus Central",
        "tipo": "Cancha de Fútbol",
        "deporte": "Fútbol",
        "superficie": "Césped natural",
        "ubicacion": "Campus Central",
    },
    "CAMPUS-CANCHA02": {
        "nombre": "Cancha de Futsal Marcelo Quiroga",
        "tipo": "Cancha de Futsal",
        "deporte": "Futsal",
        "superficie": "",
        "ubicacion": "Módulo Marcelo Quiroga",
    },
    "CAMPUS-POLI01": {
        "nombre": "Polideportivo Facultad de Derecho",
        "tipo": "Polideportivo",
        "deporte": "Fútbol, Básquetbol, Voleibol",
        "superficie": "",
        "ubicacion": "Facultad de Derecho",
    },
    "CU-ESTADIO01": {
        "nombre": "Estadio Universitario UAGRM",
        "tipo": "Estadio",
        "deporte": "Fútbol",
        "superficie": "Césped natural",
        "ubicacion": "Complejo Estadio Universitario",
    },
    "CU-CANCHA01": {
        "nombre": "Cancha de Futsal Parqueo 2",
        "tipo": "Cancha Polifuncional",
        "deporte": "Futsal, Básquetbol",
        "superficie": "",
        "ubicacion": "Sobre Parqueo 2",
    },
    "CU-CANCHA02": {
        "nombre": "Cancha de Futsal Parqueo 1",
        "tipo": "Cancha Polifuncional",
        "deporte": "Futsal, Básquetbol",
        "superficie": "",
        "ubicacion": "Sobre Parqueo 1",
    },
    "CU-CANCHA03": {
        "nombre": "Cancha Polifuncional Norte",
        "tipo": "Cancha Polifuncional",
        "deporte": "Futsal, Básquetbol",
        "superficie": "",
        "ubicacion": "Módulos Ciudadela Universitaria",
    },
    "CU-CANCHA04": {
        "nombre": "Cancha Polifuncional Este",
        "tipo": "Cancha Polifuncional",
        "deporte": "Futsal, Básquetbol",
        "superficie": "",
        "ubicacion": "Módulos Ciudadela Universitaria",
    },
    "CU-CANCHA05": {
        "nombre": "Cancha Sintética Contaduría Pública",
        "tipo": "Cancha de Fútbol",
        "deporte": "Fútbol",
        "superficie": "Césped sintético",
        "ubicacion": "Facultad de Contaduría Pública",
    },
    "CU-CANCHA06": {
        "nombre": "Cancha Sintética Facultad de Tecnología",
        "tipo": "Cancha de Fútbol",
        "deporte": "Fútbol, Básquetbol",
        "superficie": "Césped sintético",
        "ubicacion": "Facultad de Tecnología",
    },
    "CU-CANCHA07": {
        "nombre": "Cancha Sintética Veterinaria",
        "tipo": "Cancha de Fútbol",
        "deporte": "Fútbol",
        "superficie": "Césped sintético",
        "ubicacion": "Facultad de Veterinaria",
    },
    "CU-GIM01": {
        "nombre": "Gimnasio Universitario UAGRM",
        "tipo": "Gimnasio",
        "deporte": "Acondicionamiento Físico",
        "superficie": "",
        "ubicacion": "Ciudadela Universitaria",
    },
    "CU-FITNESS01": {
        "nombre": "Parque de Calistenia Norte",
        "tipo": "Área de Calistenia",
        "deporte": "Calistenia",
        "superficie": "",
        "ubicacion": "Ciudadela Universitaria",
    },
    "CU-FITNESS02": {
        "nombre": "Parque de Calistenia Sur",
        "tipo": "Área de Calistenia",
        "deporte": "Calistenia",
        "superficie": "",
        "ubicacion": "Ciudadela Universitaria",
    },
    "CU-POLI01": {
        "nombre": "Coliseo Polideportivo UAGRM",
        "tipo": "Coliseo / Polideportivo",
        "deporte": "Multideportivo",
        "superficie": "",
        "ubicacion": "Ciudadela Universitaria",
    },
}


def _to_multipolygon(geometry: dict) -> dict:
    gtype = geometry.get("type")
    if gtype == "MultiPolygon":
        return geometry
    if gtype == "Polygon":
        return {"type": "MultiPolygon", "coordinates": [geometry["coordinates"]]}
    raise ValueError(f"Se esperaba Polygon o MultiPolygon, recibido: {gtype}")


def _osm_classification(props: dict) -> tuple[str, str, str]:
    leisure = props.get("leisure")
    sport = (props.get("sport") or "").lower()
    if leisure == "swimming_pool":
        return "PISC", "Piscina", "Natación"
    if leisure == "sports_centre":
        return "POLI", "Polideportivo", "Multideportivo"
    if leisure == "track":
        return "PISTA", "Pista de Atletismo", "Atletismo"
    if sport == "soccer":
        return "CANCHA", "Cancha de Fútbol", "Fútbol"
    if ";" in sport or sport == "multi":
        return "CANCHA", "Cancha Polifuncional", "Multideportivo"
    return "DEPORTIVO", "Campo Deportivo", "Multideportivo"


def build_combined_dataset() -> tuple[list[dict], dict]:
    with DIGITIZED_GEOJSON.open(encoding="utf-8") as fh:
        dig_fc = json.load(fh)

    with DIGITIZED_CSV.open(encoding="utf-8-sig") as fh:
        dig_summary = {row["codigo"]: row for row in csv.DictReader(fh)}

    with RECONCILIATION_JSON.open(encoding="utf-8") as fh:
        rec_by_code = {
            r["codigo"]: r for r in json.load(fh).get("records", [])
        }

    with OSM_CANDIDATES_GEOJSON.open(encoding="utf-8") as fh:
        osm_fc = json.load(fh)
    osm_by_id = {f["properties"]["osm_id"]: f for f in osm_fc.get("features", [])}

    rows: list[dict] = []
    features: list[dict] = []
    matched_osm_ids: set[str] = set()

    # 1. Las 15 instalaciones digitalizadas con nombres y atributos SIG coherentes
    for feat in dig_fc.get("features", []):
        p = feat.get("properties", {})
        codigo = p["codigo"]
        summary = dig_summary.get(codigo, {})
        rec = rec_by_code.get(codigo, {})
        osm_match = summary.get("osm_match") or ""
        if osm_match:
            matched_osm_ids.add(osm_match)
        osm_props = (osm_by_id.get(osm_match) or {}).get("properties", {})

        profile = DIGITIZED_PROFILES.get(codigo, {})
        sede_code = p.get("sede") or summary.get("sede") or ""
        superficie = profile.get("superficie") or SURFACE_LABELS.get(
            osm_props.get("surface") or "", ""
        )
        area_val = summary.get("area_m2") or rec.get("digitized_area_m2")

        row = {
            "CODIGO": codigo,
            "NOMBRE": profile.get("nombre") or p.get("nombre") or codigo,
            "TIPO": profile.get("tipo") or p.get("tipo") or "Campo Deportivo",
            "DEPORTE": profile.get("deporte") or "",
            "SUPERFICIE": superficie,
            "SEDE": SEDE_LABELS.get(sede_code, sede_code),
            "UBICACION": profile.get("ubicacion") or SEDE_LABELS.get(sede_code, sede_code),
            "AREA_M2": float(area_val) if area_val not in (None, "") else None,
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

    # 2. Polígonos adicionales detectados en OSM (El Vallecito y zona aledaña)
    used_codes = {r["CODIGO"] for r in rows}
    seq_by_group: dict[str, int] = {}
    for feat in osm_fc.get("features", []):
        osm_props = feat.get("properties", {})
        osm_id = osm_props.get("osm_id", "")
        if osm_id in matched_osm_ids:
            continue
        if feat.get("geometry", {}).get("type") not in {"Polygon", "MultiPolygon"}:
            continue

        sede_code = BOUNDARY_TO_SEDE.get(osm_props.get("boundary_ref") or "", "EXT")
        sede_label = SEDE_LABELS.get(sede_code, "Zona Universitaria")
        short_prefix = {"CAMPUS": "CAMPUS", "CU": "CU", "VALLECITO": "VAL"}.get(
            sede_code, "EXT"
        )
        cat_code, tipo_label, deporte_label = _osm_classification(osm_props)
        superficie = SURFACE_LABELS.get(osm_props.get("surface") or "", "")

        is_inside = osm_props.get("spatial_rel") == "contenido"
        code_suffix = cat_code if (is_inside or cat_code == "PISC") else f"EXT-{cat_code}"
        group_key = f"{short_prefix}-{code_suffix}"
        seq_by_group[group_key] = seq_by_group.get(group_key, 0) + 1
        idx = seq_by_group[group_key]

        codigo = f"{group_key}{idx:02d}"
        while codigo in used_codes:
            idx += 1
            seq_by_group[group_key] = idx
            codigo = f"{group_key}{idx:02d}"
        used_codes.add(codigo)

        if osm_props.get("name"):
            nombre = str(osm_props["name"]).strip()
        elif superficie == "Césped sintético" and tipo_label == "Cancha de Fútbol":
            nombre = f"Cancha Sintética Aledaña {idx} ({short_prefix})"
        elif is_inside:
            nombre = f"{tipo_label} — {sede_label}"
        else:
            nombre = f"{tipo_label} Aledaña {idx} ({short_prefix})"

        ubicacion = "Dentro del predio" if is_inside else "Zona aledaña"

        row = {
            "CODIGO": codigo,
            "NOMBRE": nombre,
            "TIPO": tipo_label,
            "DEPORTE": deporte_label,
            "SUPERFICIE": superficie,
            "SEDE": sede_label,
            "UBICACION": ubicacion,
            "AREA_M2": osm_props.get("area_m2_preliminar"),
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


def export_shapefile(geojson_path: Path, out_dir: Path) -> tuple[Path, Path]:
    import geopandas as gpd

    shp_path = out_dir / "campos_deportivos_combinados.shp"
    zip_path = out_dir / "campos_deportivos_combinados_arcgis.zip"

    gdf = gpd.read_file(geojson_path)
    if "id" in gdf.columns:
        gdf = gdf.drop(columns=["id"])
    gdf = gdf.set_crs("EPSG:4326", allow_override=True)
    gdf.to_file(shp_path, engine="pyogrio", encoding="UTF-8")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ext in (".shp", ".dbf", ".shx", ".prj", ".cpg"):
            companion = out_dir / f"campos_deportivos_combinados{ext}"
            if companion.exists():
                zf.write(companion, arcname=companion.name)

    return shp_path, zip_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera tabla SIG combinada (CSV, GeoJSON y opcionalmente Shapefile .shp/.dbf/.prj/.zip)."
    )
    parser.add_argument(
        "--with-shp",
        action="store_true",
        help="Generar además .shp, .dbf, .shx, .prj, .cpg y .zip usando GeoPandas/Pyogrio.",
    )
    args = parser.parse_args()

    rows, geojson = build_combined_dataset()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = OUT_DIR / "campos_deportivos_combinados.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    gj_text = json.dumps(geojson, ensure_ascii=False, indent=2)
    gj_out = OUT_DIR / "campos_deportivos_combinados.geojson"
    gj_out.write_text(gj_text, encoding="utf-8")

    summary = {
        "status": "ok",
        "total_rows": len(rows),
        "columns": COLUMNS,
        "csv": str(csv_path.relative_to(REPO_ROOT)),
        "geojson": str(gj_out.relative_to(REPO_ROOT)),
    }

    if (REPO_ROOT / "Frontend/public").exists():
        FRONTEND_PUBLIC_DATA.mkdir(parents=True, exist_ok=True)
        gj_public = FRONTEND_PUBLIC_DATA / "campos_deportivos_combinados.geojson"
        gj_public.write_text(gj_text, encoding="utf-8")
        summary["frontend_public"] = str(gj_public.relative_to(REPO_ROOT))

    if args.with_shp:
        shp_path, zip_path = export_shapefile(gj_out, OUT_DIR)
        summary["shp"] = str(shp_path.relative_to(REPO_ROOT))
        summary["zip"] = str(zip_path.relative_to(REPO_ROOT))

    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()

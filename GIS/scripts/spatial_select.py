"""Selección espacial de candidatos deportivos frente a polígonos candidatos de límites universitarios.

IMPORTANTE:
- Los límites en GIS/data/raw/boundaries/limites_universitarios_osm_raw.geojson son
  CANDIDATOS a límites universitarios, no límites institucionales oficiales confirmados.
- La contención, intersección o cercanía espacial sirve únicamente para priorizar la
  revisión humana en QGIS/ArcMap; JAMÁS confirma automáticamente propiedad UAGRM ni
  modifica GIS/data/review/review_manifest.json.
"""

import argparse
import csv
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

from common import (
    BOUNDARIES_RAW,
    PROCESSED_DIR,
    QGIS_WORK_DIR,
    RAW,
    REVIEW_MANIFEST,
    collection,
    digest,
    issues,
    load_review_manifest,
    read,
    validate_crs_epsg4326,
    validate_geometry_dict,
    write,
)

DEFAULT_BUFFER_M = 150.0
DEFAULT_METRIC_EPSG = 32720  # WGS 84 / UTM zone 20S (Santa Cruz de la Sierra, Bolivia)


def load_and_validate_boundaries(boundaries_path: Path):
    from shapely.geometry import shape

    data = read(boundaries_path)
    if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
        raise ValueError("El archivo de límites debe ser un GeoJSON FeatureCollection")
    validate_crs_epsg4326(data)

    features = data["features"]
    if not features:
        raise ValueError("El archivo de límites no contiene polígonos")

    validated = []
    invalid_records = []
    for idx, feat in enumerate(features):
        props = feat.get("properties") if isinstance(feat.get("properties"), dict) else {}
        geom = feat.get("geometry")
        b_id = (
            feat.get("id")
            or props.get("@id")
            or props.get("codigo")
            or props.get("name")
            or f"boundary/{idx}"
        )
        b_name = props.get("name") or props.get("nombre") or str(b_id)
        errs = validate_geometry_dict(geom, allowed_types={"Polygon", "MultiPolygon"})
        if errs:
            invalid_records.append({"index": idx, "boundary_id": str(b_id), "errors": errs})
            continue
        validated.append(
            {
                "id": str(b_id),
                "name": str(b_name),
                "properties": props,
                "geometry": shape(geom),
            }
        )

    if invalid_records:
        raise ValueError(
            f"Se encontraron {len(invalid_records)} límites universitarios con geometría inválida "
            f"(no se reparan silenciosamente): {invalid_records[:3]}"
        )
    return data, validated


def run_spatial_selection(
    sports_path: Path = RAW,
    boundaries_path: Path = BOUNDARIES_RAW,
    *,
    buffer_m: float = DEFAULT_BUFFER_M,
    metric_epsg: int = DEFAULT_METRIC_EPSG,
    manifest_path: Path = REVIEW_MANIFEST,
    work_dir: Path = QGIS_WORK_DIR,
    report_path: Path = PROCESSED_DIR / "spatial_selection_report.json",
):
    from pyproj import Transformer
    from shapely.geometry import shape
    from shapely.ops import transform as shapely_transform

    if buffer_m < 0:
        raise ValueError("buffer_m debe ser mayor o igual a 0")

    sports_data = read(sports_path)
    if sports_data.get("type") != "FeatureCollection" or not isinstance(
        sports_data.get("features"), list
    ):
        raise ValueError("El archivo deportivo debe ser un GeoJSON FeatureCollection")
    validate_crs_epsg4326(sports_data)

    _, boundaries = load_and_validate_boundaries(boundaries_path)
    manifest = load_review_manifest(manifest_path)
    human_reviews = manifest.get("reviews", {})

    to_metric = Transformer.from_crs("EPSG:4326", f"EPSG:{metric_epsg}", always_xy=True).transform
    boundaries_metric = [
        {**b, "geom_m": shapely_transform(to_metric, b["geometry"])} for b in boundaries
    ]

    counts = Counter()
    all_out = []
    candidates_out = []
    invalid_sports = []

    for idx, original in enumerate(sports_data["features"]):
        errs = issues(original, allow_survey_id=False)
        if errs:
            invalid_sports.append({"index": idx, "osm_id": original.get("id"), "errors": errs})
            continue

        geom_wgs = shape(original["geometry"])
        geom_m = shapely_transform(to_metric, geom_wgs)

        contained_by = []
        intersected_by = []
        nearest_dist = None
        nearest_boundary = None

        for b in boundaries_metric:
            bg = b["geometry"]
            bm = b["geom_m"]
            if bg.covers(geom_wgs) or geom_wgs.within(bg):
                contained_by.append(b["name"])
            elif bg.intersects(geom_wgs):
                intersected_by.append(b["name"])

            dist_m = round(float(geom_m.distance(bm)), 2)
            if nearest_dist is None or dist_m < nearest_dist:
                nearest_dist = dist_m
                nearest_boundary = b["name"]

        if contained_by:
            relation = "contenido"
            matched = contained_by
            distance_m = 0.0
        elif intersected_by:
            relation = "intersectado"
            matched = intersected_by
            distance_m = 0.0
        elif nearest_dist is not None and nearest_dist <= buffer_m:
            relation = "cercano"
            matched = [nearest_boundary] if nearest_boundary else []
            distance_m = nearest_dist
        else:
            relation = "exterior"
            matched = [nearest_boundary] if nearest_boundary else []
            distance_m = nearest_dist

        counts[relation] += 1
        p = original["properties"]
        osm_id = p.get("@id")
        rev = human_reviews.get(osm_id, {})
        review_status = rev.get("status", "pendiente")

        flat_feat = {
            "type": "Feature",
            "id": original.get("id", osm_id),
            "properties": {
                "osm_id": osm_id,
                "name": p.get("name"),
                "leisure": p.get("leisure"),
                "sport": p.get("sport"),
                "surface": p.get("surface"),
                "access": p.get("access"),
                "operator": p.get("operator"),
                "building": p.get("building"),
                "source": p.get("source"),
                "spatial_rel": relation,
                "distance_m": distance_m,
                "boundary_ref": "; ".join(matched),
                "review_status": review_status,
                "ownership_confirmed": False,
                "boundaries_status": "candidato_no_oficial",
            },
            "geometry": deepcopy(original["geometry"]),
        }
        all_out.append(flat_feat)
        if relation in {"contenido", "intersectado", "cercano"}:
            candidates_out.append(flat_feat)

    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    write(work_dir / "spatial_candidates_work.geojson", collection(candidates_out, sports_data))
    write(work_dir / "spatial_all_classified_work.geojson", collection(all_out, sports_data))

    csv_fields = [
        "record_id",
        "spatial_rel",
        "distance_m",
        "boundary_ref",
        "osm_name",
        "osm_leisure",
        "osm_sport",
        "osm_geom_type",
        "status",
        "entity_type",
        "codigo",
        "nombre",
        "sede",
        "tipo",
        "material",
        "acceso",
        "evidence",
        "verified_at",
        "notes",
        "reviewer",
        "osm_origin",
        "geometry_file",
        "grupo_id",
    ]
    with (work_dir / "spatial_candidates_review.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as fh:
        w = csv.DictWriter(fh, fieldnames=csv_fields)
        w.writeheader()
        for feat in candidates_out:
            pr = feat["properties"]
            rev = human_reviews.get(pr["osm_id"], {})
            w.writerow(
                {
                    "record_id": pr["osm_id"],
                    "spatial_rel": pr["spatial_rel"],
                    "distance_m": pr["distance_m"],
                    "boundary_ref": pr["boundary_ref"],
                    "osm_name": pr.get("name") or "",
                    "osm_leisure": pr.get("leisure") or "",
                    "osm_sport": pr.get("sport") or "",
                    "osm_geom_type": feat["geometry"]["type"],
                    "status": rev.get("status", "pendiente"),
                    "entity_type": rev.get("entity_type")
                    or ("edificio" if pr.get("building") else "area"),
                    "codigo": rev.get("codigo") or "",
                    "nombre": rev.get("nombre") or pr.get("name") or "",
                    "sede": rev.get("sede") or "",
                    "tipo": rev.get("tipo") or "",
                    "material": rev.get("material") or "",
                    "acceso": rev.get("acceso") or "",
                    "evidence": rev.get("evidence") or "",
                    "verified_at": rev.get("verified_at") or "",
                    "notes": rev.get("notes") or "",
                    "reviewer": rev.get("reviewer") or "",
                    "osm_origin": pr["osm_id"],
                    "geometry_file": rev.get("geometry_file") or "",
                    "grupo_id": 18,
                }
            )

    report = {
        "status": "completed",
        "crs": "EPSG:4326",
        "metric_epsg": f"EPSG:{metric_epsg}",
        "buffer_m": buffer_m,
        "source_path": str(Path(sports_path).as_posix()),
        "source_sha256": digest(sports_path),
        "boundaries_path": str(Path(boundaries_path).as_posix()),
        "boundaries_sha256": digest(boundaries_path),
        "boundaries_count": len(boundaries),
        "boundaries_status": "candidato_no_oficial",
        "total_sports_evaluated": len(all_out),
        "invalid_sports_skipped": len(invalid_sports),
        "counts": {
            "contenido": counts["contenido"],
            "intersectado": counts["intersectado"],
            "cercano": counts["cercano"],
            "exterior": counts["exterior"],
        },
        "spatial_candidates_total": len(candidates_out),
        "human_reviews_preserved": len(human_reviews),
        "auto_confirmed": 0,
        "warning": (
            "Los límites son candidatos OSM no oficiales. La selección espacial NO confirma "
            "pertenencia a la UAGRM; cada candidato requiere verificación y evidencia en review_manifest.json."
        ),
        "outputs": {
            "candidates_geojson": str((work_dir / "spatial_candidates_work.geojson").as_posix()),
            "all_classified_geojson": str((work_dir / "spatial_all_classified_work.geojson").as_posix()),
            "review_csv": str((work_dir / "spatial_candidates_review.csv").as_posix()),
        },
    }
    write(report_path, report)
    return report


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Selección espacial de candidatos deportivos OSM usando límites universitarios "
            "candidatos en EPSG:4326 (no confirma pertenencia automáticamente)."
        )
    )
    parser.add_argument("--input", type=Path, default=RAW)
    parser.add_argument("--boundaries", type=Path, default=BOUNDARIES_RAW)
    parser.add_argument("--buffer-m", type=float, default=DEFAULT_BUFFER_M)
    parser.add_argument("--metric-epsg", type=int, default=DEFAULT_METRIC_EPSG)
    parser.add_argument("--review-manifest", type=Path, default=REVIEW_MANIFEST)
    args = parser.parse_args()

    if not args.boundaries.exists():
        print(
            json.dumps(
                {
                    "status": "awaiting_boundaries",
                    "expected_boundaries_path": str(args.boundaries.as_posix()),
                    "message": (
                        "Archivo de límites universitarios aún no encontrado. Coloca el GeoJSON "
                        "en GIS/data/raw/boundaries/limites_universitarios_osm_raw.geojson "
                        "(polígonos en EPSG:4326) o indica --boundaries <ruta>."
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        raise SystemExit(1)

    report = run_spatial_selection(
        args.input,
        args.boundaries,
        buffer_m=args.buffer_m,
        metric_epsg=args.metric_epsg,
        manifest_path=args.review_manifest,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

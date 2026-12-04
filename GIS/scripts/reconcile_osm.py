"""Reconciliación espacial entre la digitalización manual y los datos OSM.

Este informe es de auditoría: una coincidencia geométrica con OSM NO confirma
pertenencia a la UAGRM. Sirve para detectar duplicados, solapes y registros
digitalizados que no tienen referencia OSM.

Salidas:
    data/review/digitized/osm_reconciliation_report.json
    data/review/digitized/osm_reconciliation_report.md
"""

import argparse
import csv
import json
from pathlib import Path

from common import (
    DIGITIZED_DIR,
    RAW,
    REVIEW_MANIFEST,
    VALLECITO_RAW,
    load_review_manifest,
    read,
    write,
)

METRIC_EPSG = 32720  # WGS 84 / UTM zone 20S


def _metric_geometries(features):
    from pyproj import Transformer
    from shapely.geometry import shape
    from shapely.ops import transform as shapely_transform

    to_metric = Transformer.from_crs(
        "EPSG:4326", f"EPSG:{METRIC_EPSG}", always_xy=True
    ).transform
    out = []
    for feature in features:
        geom = feature.get("geometry")
        if not geom:
            continue
        shape_geom = shape(geom)
        out.append((feature, shape_geom, shapely_transform(to_metric, shape_geom)))
    return out


def _load_declared_matches(resumen_csv: Path) -> dict[str, str | None]:
    if not resumen_csv.exists():
        return {}
    with resumen_csv.open("r", encoding="utf-8-sig", newline="") as fh:
        return {
            row["codigo"]: (row.get("osm_match") or None)
            for row in csv.DictReader(fh)
            if row.get("codigo")
        }


def _relationship(digitized_m, intersection_m2, iou, distance_m):
    digit_area = digitized_m.area
    if iou >= 0.5:
        return "coincide"
    if intersection_m2 > 0 and digit_area > 0 and intersection_m2 / digit_area >= 0.5:
        return "solapa_principal"
    if intersection_m2 > 0:
        return "solapa_parcial"
    if distance_m <= 10:
        return "cercano_10m"
    if distance_m <= 50:
        return "cercano_50m"
    return "sin_coincidencia"


def build_report(manifest_path=REVIEW_MANIFEST, raw_path=RAW, extra_raw_paths=None, output_dir=DIGITIZED_DIR):
    manifest = load_review_manifest(manifest_path)
    digitized = []
    for record_id, entry in manifest.get("reviews", {}).items():
        geom = entry.get("geometry")
        if not geom or entry.get("source_type") != "manual_survey":
            continue
        digitized.append(
            {
                "type": "Feature",
                "id": record_id,
                "properties": {
                    "codigo": entry.get("codigo"),
                    "nombre": entry.get("nombre"),
                    "entity_type": entry.get("entity_type"),
                    "status": entry.get("status"),
                },
                "geometry": geom,
            }
        )

    osm_features = []
    seen_ids = set()
    for path in [raw_path, *(extra_raw_paths or [])]:
        path = Path(path)
        if not path.exists():
            continue
        for feature in read(path).get("features", []):
            osm_id = feature.get("properties", {}).get("@id") or feature.get("id")
            if not osm_id or osm_id in seen_ids:
                continue
            seen_ids.add(osm_id)
            osm_features.append(feature)

    digitized_metric = _metric_geometries(digitized)
    osm_metric = _metric_geometries(osm_features)
    declared = _load_declared_matches(output_dir / "campus_modulos_15_resumen.csv")

    records = []
    for d_feature, d_geom, d_metric in digitized_metric:
        d_props = d_feature["properties"]
        candidates = []
        for o_feature, o_geom, o_metric in osm_metric:
            o_props = o_feature.get("properties", {})
            try:
                intersection = d_metric.intersection(o_metric).area
                union = d_metric.union(o_metric).area
                distance = d_metric.distance(o_metric)
            except Exception:  # geometría corrupta: se reporta sin coincidencia
                continue
            iou = (intersection / union) if union else 0.0
            candidates.append(
                {
                    "osm_id": o_props.get("@id") or o_feature.get("id"),
                    "osm_name": o_props.get("name"),
                    "osm_sport": o_props.get("sport"),
                    "osm_geom_type": (o_feature.get("geometry") or {}).get("type"),
                    "intersection_m2": round(intersection, 2),
                    "iou": round(iou, 4),
                    "distance_m": round(distance, 2),
                }
            )

        candidates.sort(key=lambda c: (-c["iou"], c["distance_m"], c["osm_id"] or ""))
        best = candidates[0] if candidates else None
        if best:
            best["relationship"] = _relationship(
                d_metric, best["intersection_m2"], best["iou"], best["distance_m"]
            )
            best["declared_match"] = declared.get(d_props["codigo"])
            best["declared_matches_computed"] = (
                best["declared_match"] is None or best["declared_match"] == best["osm_id"]
            )
        overlaps = [c for c in candidates if c["intersection_m2"] > 1.0]
        records.append(
            {
                "record_id": d_feature["id"],
                "codigo": d_props["codigo"],
                "nombre": d_props["nombre"],
                "entity_type": d_props["entity_type"],
                "status": d_props["status"],
                "digitized_area_m2": round(d_metric.area, 2),
                "declared_osm_match": declared.get(d_props["codigo"]),
                "best_match": best,
                "osm_overlaps": overlaps[:5],
                "osm_overlap_count": len(overlaps),
            }
        )

    relationship_counts = {}
    for record in records:
        rel = record["best_match"]["relationship"] if record["best_match"] else "sin_datos"
        relationship_counts[rel] = relationship_counts.get(rel, 0) + 1

    matched_ids = {
        record["best_match"]["osm_id"]
        for record in records
        if record["best_match"] and record["best_match"]["intersection_m2"] > 1.0
    }
    osm_without_digitized = [
        {
            "osm_id": feature.get("properties", {}).get("@id") or feature.get("id"),
            "name": feature.get("properties", {}).get("name"),
            "sport": feature.get("properties", {}).get("sport"),
            "leisure": feature.get("properties", {}).get("leisure"),
        }
        for feature in osm_features
        if (feature.get("properties", {}).get("@id") or feature.get("id")) not in matched_ids
    ]

    return {
        "schema_version": 1,
        "warning": (
            "La coincidencia espacial con OSM es solo referencial y NO prueba "
            "pertenencia a la UAGRM. No se confirma ningún registro por este informe."
        ),
        "method": f"Intersección/IoU y distancia en EPSG:{METRIC_EPSG} (WGS84 / UTM 20S).",
        "source_sha256": {
            "osm_raw": "c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6",
            "vallecito_raw": "892930c39916ccd48a77109c922509608531ff30d5197a63e1fa7886796fe55a",
        },
        "digitized_records": len(records),
        "osm_features_compared": len(osm_features),
        "relationship_counts": relationship_counts,
        "declared_mismatches": [
            record for record in records if not (record["best_match"] or {}).get("declared_matches_computed", True)
        ],
        "records": records,
        "osm_without_digitized_match": osm_without_digitized,
    }


def _render_markdown(report: dict) -> str:
    lines = [
        "# Reconciliación OSM vs digitalización manual (Grupo 18)",
        "",
        "> **Advertencia:** la coincidencia espacial es referencial. No confirma pertenencia UAGRM.",
        "",
        f"- Registros digitalizados comparados: **{report['digitized_records']}**",
        f"- Elementos OSM comparados: **{report['osm_features_compared']}**",
        f"- Método: {report['method']}",
        "",
        "## Resumen por relación",
        "",
        "| Relación | Registros |",
        "|---|---:|",
    ]
    for rel, count in sorted(report["relationship_counts"].items()):
        lines.append(f"| `{rel}` | {count} |")

    lines += [
        "",
        "## Detalle",
        "",
        "| Código | Tipo | Área m² | Mejor OSM | Nombre OSM | IoU | Dist. m | Relación |",
        "|---|---|---:|---|---|---:|---:|---|",
    ]
    for record in report["records"]:
        best = record["best_match"] or {}
        lines.append(
            "| {codigo} | {entity_type} | {area:.2f} | {osm_id} | {name} | {iou:.3f} | {dist:.2f} | `{rel}` |".format(
                codigo=record["codigo"],
                entity_type=record["entity_type"],
                area=record["digitized_area_m2"],
                osm_id=best.get("osm_id") or "—",
                name=(best.get("osm_name") or "—").replace("|", "/"),
                iou=best.get("iou", 0.0),
                dist=best.get("distance_m", 0.0),
                rel=best.get("relationship", "sin_datos"),
            )
        )

    if report["declared_mismatches"]:
        lines += ["", "## Discrepancias con el `osm_match` declarado", ""]
        for record in report["declared_mismatches"]:
            best = record["best_match"]
            lines.append(
                f"- `{record['codigo']}`: declarado `{record['declared_osm_match']}`, "
                f"mejor coincidencia `{best['osm_id']}` ({best['relationship']})."
            )

    lines += [
        "",
        "## Cómo usar este informe",
        "",
        "1. Revisar los registros con relación `sin_coincidencia` o `cercano_*`: pueden ser",
        "   instalaciones no mapeadas en OSM y requerir evidencia de campo.",
        "2. Revisar `solapa_parcial`: puede haber duplicados o digitalizaciones imprecisas.",
        "3. No cambiar el estado del manifiesto solo por coincidir con OSM.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Genera el informe de reconciliación OSM vs digitalización manual (auditoría)."
    )
    parser.add_argument("--manifest", type=Path, default=REVIEW_MANIFEST)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--extra-raw", type=Path, default=VALLECITO_RAW)
    parser.add_argument("--output-dir", type=Path, default=DIGITIZED_DIR)
    args = parser.parse_args()

    extra = [args.extra_raw] if args.extra_raw and args.extra_raw.exists() else []
    report = build_report(args.manifest, args.raw, extra, args.output_dir)
    json_path = args.output_dir / "osm_reconciliation_report.json"
    md_path = args.output_dir / "osm_reconciliation_report.md"
    write(json_path, report)
    md_path.write_text(_render_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "records": report["digitized_records"],
                "osm_compared": report["osm_features_compared"],
                "relationship_counts": report["relationship_counts"],
                "declared_mismatches": len(report["declared_mismatches"]),
                "json": str(json_path),
                "markdown": str(md_path),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

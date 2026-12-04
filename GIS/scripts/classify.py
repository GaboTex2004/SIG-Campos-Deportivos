import argparse
import json
from copy import deepcopy
from pathlib import Path

from common import (
    EXPECTED_GEOM_TYPES,
    PROCESSED_DIR,
    RAW,
    REJECTED_DIR,
    REVIEW_MANIFEST,
    ROOT,
    collection,
    digest,
    issues,
    load_review_manifest,
    read,
    write,
)
from validate import validate


def _merge_review(feature, review_entry, nominal_candidate):
    f = deepcopy(feature)
    p = f["properties"]
    original_tags = deepcopy(feature["properties"])
    sports = p.get("sport", "").split(";") if p.get("sport") else []

    if review_entry:
        status = review_entry.get("status", "pendiente")
        evidence = review_entry.get("evidence")
        review_sports = review_entry.get("sports")
        if isinstance(review_sports, list) and review_sports:
            sports = [str(s).strip().lower() for s in review_sports if str(s).strip()]
        # Never promote to confirmado without explicit evidence
        if status == "confirmado" and (not evidence or not str(evidence).strip()):
            status = "pendiente"
        if review_entry.get("geometry") is not None:
            f["geometry"] = deepcopy(review_entry["geometry"])
            geometry_source = review_entry.get("geometry_file") or "manual_digitization"
        else:
            geometry_source = "osm_raw"
        p["_review"] = {
            "status": status,
            "candidate": nominal_candidate,
            "entity_type": review_entry.get("entity_type", "area"),
            "codigo": review_entry.get("codigo"),
            "nombre": review_entry.get("nombre") or p.get("name"),
            "sede": review_entry.get("sede"),
            "tipo": review_entry.get("tipo"),
            "material": review_entry.get("material"),
            "acceso": review_entry.get("acceso"),
            "uso": review_entry.get("uso"),
            "pisos": review_entry.get("pisos"),
            "ascensor": review_entry.get("ascensor"),
            "accesible": review_entry.get("accesible"),
            "techado": review_entry.get("techado"),
            "evidence": evidence,
            "verified_at": review_entry.get("verified_at"),
            "notes": review_entry.get("notes"),
            "reviewer": review_entry.get("reviewer"),
            "osm_origin": review_entry.get("osm_origin") or p.get("@id"),
            "source_type": review_entry.get("source_type", "osm"),
            "geometry_source": geometry_source,
            "reason": review_entry.get("notes")
            or ("Revisión humana registrada" if status != "pendiente" else "Revisión humana pendiente"),
            "sports": sports,
            "original_tags": original_tags,
        }
    else:
        # Inferir la capa desde la geometría real para no rechazar puntos y
        # líneas OSM en el modelo mixto (Point -> punto_interes, LineString -> via).
        geom_type = (feature.get("geometry") or {}).get("type")
        if geom_type == "Point":
            entity_type = "punto_interes"
        elif geom_type == "LineString":
            entity_type = "via"
        else:
            entity_type = "area"
        p["_review"] = {
            "status": "pendiente",
            "candidate": nominal_candidate,
            "entity_type": entity_type,
            "evidence": None,
            "verified_at": None,
            "notes": None,
            "reviewer": None,
            "osm_origin": p.get("@id"),
            "source_type": "osm",
            "geometry_source": "osm_raw",
            "reason": (
                "Indicio nominal u operador; requiere evidencia institucional y verificación"
                if nominal_candidate
                else "Sin evidencia suficiente de pertenencia universitaria"
            ),
            "sports": sports,
            "original_tags": original_tags,
        }
    return f


def _build_manual_feature(record_id: str, review_entry: dict):
    geom = review_entry.get("geometry")
    if geom is None:
        return None
    status = review_entry.get("status", "pendiente")
    evidence = review_entry.get("evidence")
    if status == "confirmado" and (not evidence or not str(evidence).strip()):
        status = "pendiente"
    feature = {
        "type": "Feature",
        "id": record_id,
        "properties": {
            "@id": record_id,
            "name": review_entry.get("nombre"),
            "_review": {
                "status": status,
                "candidate": True,
                "entity_type": review_entry.get("entity_type", "area"),
                "codigo": review_entry.get("codigo"),
                "nombre": review_entry.get("nombre"),
                "sede": review_entry.get("sede"),
                "tipo": review_entry.get("tipo"),
                "material": review_entry.get("material"),
                "acceso": review_entry.get("acceso"),
                "uso": review_entry.get("uso"),
                "pisos": review_entry.get("pisos"),
                "ascensor": review_entry.get("ascensor"),
                "accesible": review_entry.get("accesible"),
                "techado": review_entry.get("techado"),
                "evidence": evidence,
                "verified_at": review_entry.get("verified_at"),
                "notes": review_entry.get("notes"),
                "reviewer": review_entry.get("reviewer"),
                "osm_origin": review_entry.get("osm_origin"),
                "source_type": "manual_survey",
                "geometry_source": review_entry.get("geometry_file") or "manual_digitization",
                "reason": review_entry.get("notes") or "Levantamiento/digitalización manual Grupo 18",
                "sports": [
                    str(s).strip().lower()
                    for s in (review_entry.get("sports") or [])
                    if str(s).strip()
                ],
                "original_tags": {},
            },
        },
        "geometry": deepcopy(geom),
    }
    return feature


def classify(data, review_manifest=None):
    reviews = (review_manifest or {}).get("reviews", {})
    seen_ids = set()
    out = []
    for original in data["features"]:
        p = original["properties"]
        osm_id = p.get("@id")
        seen_ids.add(osm_id)
        tags = json.dumps(p, ensure_ascii=False).lower()
        nominal_candidate = any(word in tags for word in ("uagrm", "univers", "moreno"))
        merged = _merge_review(original, reviews.get(osm_id), nominal_candidate)
        out.append(merged)

    for record_id, entry in reviews.items():
        if record_id in seen_ids:
            continue
        manual_feat = _build_manual_feature(record_id, entry)
        if manual_feat is not None:
            out.append(manual_feat)

    return collection(out, data)


def split_classified(classified_fc):
    confirmed = []
    discarded = []
    pending = []
    candidates = []
    review_rejected = []

    for f in classified_fc["features"]:
        rev = f["properties"]["_review"]
        status = rev.get("status", "pendiente")
        if status == "confirmado":
            entity_type = rev.get("entity_type", "area")
            geom_errors = issues(f, allow_survey_id=True)
            gtype = f.get("geometry", {}).get("type")
            if gtype not in EXPECTED_GEOM_TYPES.get(entity_type, set()):
                geom_errors.append(
                    f"Geometría {gtype} no válida para entidad {entity_type}"
                )
            if not rev.get("evidence") or not rev.get("verified_at"):
                geom_errors.append("Confirmado sin evidencia o fecha de verificación")
            if geom_errors:
                bad = deepcopy(f)
                bad["properties"]["_review_errors"] = geom_errors
                review_rejected.append(bad)
            else:
                confirmed.append(f)
        elif status == "descartado":
            discarded.append(f)
        else:
            pending.append(f)
            if rev.get("candidate"):
                candidates.append(f)

    return {
        "confirmed": confirmed,
        "discarded": discarded,
        "pending": pending,
        "candidates": candidates,
        "review_rejected": review_rejected,
    }


def run_classify(
    raw_path=RAW,
    manifest_path=REVIEW_MANIFEST,
    processed_dir=PROCESSED_DIR,
    rejected_dir=REJECTED_DIR,
):
    report = validate(raw_path)
    data = read(raw_path)
    invalid = {r["index"] for r in report["errors"]}
    valid = collection(
        [f for i, f in enumerate(data["features"]) if i not in invalid], data
    )
    manifest = load_review_manifest(manifest_path)
    classified = classify(valid, manifest)
    parts = split_classified(classified)

    processed_dir = Path(processed_dir)
    rejected_dir = Path(rejected_dir)

    write(processed_dir / "classified.geojson", classified)
    write(processed_dir / "candidates.geojson", collection(parts["candidates"], data))
    write(processed_dir / "confirmed.geojson", collection(parts["confirmed"], data))
    write(processed_dir / "discarded.geojson", collection(parts["discarded"], data))
    rejected_osm = [f for i, f in enumerate(data["features"]) if i in invalid]
    write(
        rejected_dir / "rejected.geojson",
        collection(rejected_osm + parts["review_rejected"], data),
    )

    manual_count = sum(
        1
        for f in classified["features"]
        if f["properties"]["_review"].get("source_type") == "manual_survey"
    )
    provenance = {
        "source_sha256": digest(raw_path),
        "source": report["source"],
        "review_manifest_path": str(Path(manifest_path).relative_to(ROOT).as_posix())
        if Path(manifest_path).is_relative_to(ROOT)
        else str(manifest_path),
        "review_entries_loaded": len(manifest.get("reviews", {})),
        "raw_total": report["total"],
        "valid_osm": report["valid"],
        "rejected_osm": report["invalid"],
        "manual_survey_added": manual_count,
        "confirmed": len(parts["confirmed"]),
        "discarded": len(parts["discarded"]),
        "pending": len(parts["pending"]),
        "candidates": len(parts["candidates"]),
        "review_rejected": len(parts["review_rejected"]),
        "records": [
            {"osm_id": f["properties"]["@id"], **f["properties"]["_review"]}
            for f in classified["features"]
        ],
        "rejected": report["errors"],
    }
    write(processed_dir / "provenance_manifest.json", provenance)
    return {
        "raw_total": report["total"],
        "valid_osm": report["valid"],
        "rejected_osm": report["invalid"],
        "manual_survey_added": manual_count,
        "pending": len(parts["pending"]),
        "candidates": len(parts["candidates"]),
        "confirmed": len(parts["confirmed"]),
        "discarded": len(parts["discarded"]),
        "review_rejected": len(parts["review_rejected"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=RAW)
    parser.add_argument("--review-manifest", type=Path, default=REVIEW_MANIFEST)
    args = parser.parse_args()
    summary = run_classify(args.input, args.review_manifest)
    print(json.dumps(summary, ensure_ascii=False))

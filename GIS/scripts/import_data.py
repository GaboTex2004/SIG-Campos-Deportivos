import argparse
import json
from collections import Counter
from pathlib import Path

from common import (
    CODE_RE,
    PROCESSED_DIR,
    ROOT,
    VALID_ENTITY_TYPES,
    issues,
    read,
    write,
)

ENTITY_REQUIRED_GEOM = {
    "area": "MultiPolygon",
    "edificio": "MultiPolygon",
    "punto_interes": "MultiPolygon",
    "via": "MultiPolygon",
}


def dry_run(data):
    errors = []
    codes_by_layer = {layer: set() for layer in VALID_ENTITY_TYPES}
    layer_counts = Counter()

    for idx, f in enumerate(data.get("features", [])):
        p = f.get("properties", {})
        n = p.get("_normalized", {})
        review = p.get("_review", {})
        rec_id = p.get("@id", f"index:{idx}")

        geom_errors = issues(f, allow_survey_id=True)
        for e in geom_errors:
            errors.append(f"[{rec_id}] {e}")

        entity_type = n.get("entity_type") or review.get("entity_type") or "area"
        if entity_type not in VALID_ENTITY_TYPES:
            errors.append(f"[{rec_id}] Tipo de entidad inválido: {entity_type}")
            continue
        layer_counts[entity_type] += 1

        expected_geom = ENTITY_REQUIRED_GEOM[entity_type]
        actual_geom = f.get("geometry", {}).get("type")
        if actual_geom != expected_geom:
            errors.append(
                f"[{rec_id}] Entidad {entity_type} requiere {expected_geom} (recibido: {actual_geom})"
            )

        code = n.get("codigo")
        if not code or not CODE_RE.fullmatch(code):
            errors.append(f"[{rec_id}] Código común requerido (mayúsculas, números y guiones)")
        elif code in codes_by_layer[entity_type]:
            errors.append(f"[{rec_id}] Código repetido en capa {entity_type}: {code}")
        else:
            codes_by_layer[entity_type].add(code)

        if review.get("status") != "confirmado" or not review.get("evidence"):
            errors.append(f"[{rec_id}] Evidencia de pertenencia confirmada ausente")
        if not review.get("verified_at"):
            errors.append(f"[{rec_id}] Fecha de verificación (verified_at) ausente")

        if not n.get("sede"):
            errors.append(f"[{rec_id}] Resolver FK por código de sede obligatorio")
        if entity_type in {"area", "punto_interes", "via"} and not n.get("tipo_propuesto"):
            errors.append(f"[{rec_id}] Resolver FK por código de tipo obligatorio para {entity_type}")
        if entity_type == "edificio" and not n.get("uso"):
            errors.append(f"[{rec_id}] Campo uso obligatorio para edificio")
        if n.get("grupo_id") != 18:
            errors.append(f"[{rec_id}] Autoría incorrecta (se requiere grupo_id=18)")

    rows = len(data.get("features", []))
    return {
        "mode": "dry-run",
        "rows": rows,
        "by_layer": dict(layer_counts),
        "eligible": not errors and rows > 0,
        "error_count": len(errors),
        "errors": errors,
        "blocker": (
            "Esquema propio pendiente de instalación en Supabase (public tiene 0 tablas; PostGIS ya está habilitado); "
            "adaptador transaccional --execute permanece bloqueado."
        ),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Preflight dry-run de importación GIS al esquema propio SIG Deportivo UAGRM."
    )
    p.add_argument(
        "--input",
        type=Path,
        default=PROCESSED_DIR / "transformed_confirmed.geojson",
    )
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if a.execute:
        raise SystemExit(
            "IMPORTACIÓN BLOQUEADA: falta instalar/validar el esquema propio en Supabase y contar con autorización expresa; no se abrió conexión."
        )
    target_input = a.input
    if not target_input.exists() and target_input == PROCESSED_DIR / "transformed_confirmed.geojson":
        target_input = PROCESSED_DIR / "transformed_pending.geojson"
    report = dry_run(read(target_input))
    write(PROCESSED_DIR / "import_dry_run.json", report)
    print(
        json.dumps(
            {
                "mode": report["mode"],
                "input": str(target_input),
                "rows": report["rows"],
                "by_layer": report["by_layer"],
                "eligible": report["eligible"],
                "error_count": report["error_count"],
                "blocker": report["blocker"],
            },
            ensure_ascii=False,
        )
    )
# Once the own schema is installed and validated in Supabase:
# resolve FKs by codigo inside engine.begin(), enforce grupo_id=18, upsert by codigo
# per entity table (area, edificio, punto_interes, via), persist provenance atomically,
# and rollback on any validation or DB failure. All layers require MultiPolygon.

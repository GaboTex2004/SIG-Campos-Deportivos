"""CLI de revisión humana y preparación de capas de trabajo QGIS/ArcMap (Grupo 18)."""

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from common import (
    CODE_RE,
    DATE_RE,
    DIGITIZED_DIR,
    EXPECTED_GEOM_TYPES,
    QGIS_WORK_DIR,
    RAW,
    REVIEW_DIR,
    REVIEW_MANIFEST,
    ROOT,
    VALID_ENTITY_TYPES,
    VALID_STATUSES,
    collection,
    digest,
    issues,
    load_review_manifest,
    read,
    save_review_manifest,
    valid_record_id,
    write,
)


def _parse_bool(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    norm = str(value).strip().lower()
    if norm in {"true", "1", "s", "si", "sí", "yes"}:
        return True
    if norm in {"false", "0", "n", "no"}:
        return False
    raise ValueError(f"Valor booleano inválido: {value}")


def _extract_single_geometry(geometry_path: Path):
    data = read(geometry_path)
    if data.get("type") == "Feature":
        geom = data.get("geometry")
    elif data.get("type") == "FeatureCollection":
        feats = data.get("features", [])
        if len(feats) != 1:
            raise ValueError(
                f"El archivo digitalizado debe contener exactamente 1 feature (encontrados: {len(feats)})"
            )
        geom = feats[0].get("geometry")
    elif data.get("type") in {"Point", "LineString", "Polygon", "MultiPolygon"}:
        geom = data
    else:
        raise ValueError("Formato GeoJSON digitalizado no reconocido")
    return geom


def validate_review_entry(record_id: str, entry: dict):
    errors = []
    if not valid_record_id(record_id, allow_survey_id=True):
        errors.append(
            "El identificador debe ser OSM (node|way|relation/<id>) o levantamiento (survey/<codigo>)"
        )
    status = entry.get("status", "pendiente")
    if status not in VALID_STATUSES:
        errors.append(f"Estado inválido: {status}")
    entity_type = entry.get("entity_type", "area")
    if entity_type not in VALID_ENTITY_TYPES:
        errors.append(f"Tipo de entidad inválido: {entity_type}")
    codigo = entry.get("codigo")
    if codigo and not CODE_RE.fullmatch(codigo):
        errors.append("codigo debe contener solo mayúsculas, números y guiones")
    sede = entry.get("sede")
    if sede and not CODE_RE.fullmatch(sede):
        errors.append("sede debe contener solo mayúsculas, números y guiones")
    verified_at = entry.get("verified_at")
    if verified_at and not DATE_RE.fullmatch(verified_at):
        errors.append("verified_at debe usar formato YYYY-MM-DD")
    if status == "confirmado":
        if not entry.get("evidence") or not str(entry["evidence"]).strip():
            errors.append("Para confirmar una instalación se requiere evidencia verificable")
        if not verified_at:
            errors.append("Para confirmar una instalación se requiere fecha de verificación (verified_at)")
    if entry.get("geometry") is not None:
        probe = {
            "type": "Feature",
            "id": record_id,
            "properties": {"@id": record_id},
            "geometry": entry["geometry"],
        }
        geom_errors = issues(probe, allow_survey_id=True)
        errors.extend(geom_errors)
        gtype = entry["geometry"].get("type")
        if gtype not in EXPECTED_GEOM_TYPES.get(entity_type, set()):
            errors.append(
                f"Tipo geométrico {gtype} incompatible con entidad {entity_type}"
            )
    if errors:
        raise ValueError("; ".join(errors))


def init_manifest(manifest_path=REVIEW_MANIFEST):
    manifest_path = Path(manifest_path)
    (manifest_path.parent / "digitized").mkdir(parents=True, exist_ok=True)
    if manifest_path == REVIEW_MANIFEST:
        QGIS_WORK_DIR.mkdir(parents=True, exist_ok=True)
    if manifest_path.exists():
        manifest = load_review_manifest(manifest_path)
        return {"created": False, "path": str(manifest_path), "reviews": len(manifest["reviews"])}
    manifest = load_review_manifest(manifest_path)
    save_review_manifest(manifest, manifest_path)
    return {"created": True, "path": str(manifest_path), "reviews": 0}


def upsert_review(
    record_id: str,
    status: str,
    *,
    entity_type: str = "area",
    codigo: str | None = None,
    nombre: str | None = None,
    sede: str | None = None,
    tipo: str | None = None,
    material: str | None = None,
    acceso: str | None = None,
    uso: str | None = None,
    pisos: int | None = None,
    ascensor: bool | None = None,
    accesible: bool | None = None,
    techado: bool | None = None,
    evidence: str | None = None,
    verified_at: str | None = None,
    notes: str | None = None,
    reviewer: str | None = None,
    osm_origin: str | None = None,
    geometry_file: Path | None = None,
    manifest_path=REVIEW_MANIFEST,
):
    manifest = load_review_manifest(manifest_path)
    existing = dict(manifest["reviews"].get(record_id, {}))

    geom = existing.get("geometry")
    geom_ref = existing.get("geometry_file")
    if geometry_file is not None:
        src = Path(geometry_file)
        geom = _extract_single_geometry(src)
        safe_name = record_id.replace("/", "_") + ".geojson"
        target_digitized_dir = Path(manifest_path).parent / "digitized"
        dest = target_digitized_dir / safe_name
        write(
            dest,
            {
                "type": "Feature",
                "id": record_id,
                "properties": {
                    "@id": record_id,
                    "osm_origin": osm_origin or (record_id if not record_id.startswith("survey/") else None),
                    "source": "manual_digitization",
                },
                "geometry": geom,
            },
        )
        geom_ref = (
            str(dest.relative_to(ROOT).as_posix())
            if dest.is_relative_to(ROOT)
            else str(dest.as_posix())
        )

    entry = {
        "record_id": record_id,
        "source_type": "manual_survey" if record_id.startswith("survey/") else "osm",
        "osm_origin": osm_origin if osm_origin is not None else existing.get("osm_origin"),
        "status": status,
        "entity_type": entity_type or existing.get("entity_type", "area"),
        "codigo": codigo if codigo is not None else existing.get("codigo"),
        "nombre": nombre if nombre is not None else existing.get("nombre"),
        "sede": sede if sede is not None else existing.get("sede"),
        "tipo": tipo if tipo is not None else existing.get("tipo"),
        "material": material if material is not None else existing.get("material"),
        "acceso": acceso if acceso is not None else existing.get("acceso"),
        "uso": uso if uso is not None else existing.get("uso"),
        "pisos": pisos if pisos is not None else existing.get("pisos"),
        "ascensor": ascensor if ascensor is not None else existing.get("ascensor"),
        "accesible": accesible if accesible is not None else existing.get("accesible"),
        "techado": techado if techado is not None else existing.get("techado"),
        "evidence": evidence if evidence is not None else existing.get("evidence"),
        "verified_at": verified_at if verified_at is not None else existing.get("verified_at"),
        "notes": notes if notes is not None else existing.get("notes"),
        "reviewer": reviewer if reviewer is not None else existing.get("reviewer"),
        "geometry_file": geom_ref,
        "geometry": geom,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    validate_review_entry(record_id, entry)
    manifest["reviews"][record_id] = entry
    save_review_manifest(manifest, manifest_path)
    return entry


def import_reviews_csv(csv_path: Path, manifest_path=REVIEW_MANIFEST):
    imported = 0
    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            record_id = (row.get("record_id") or "").strip()
            status = (row.get("status") or "").strip().lower()
            if not record_id or not status:
                continue
            geom_file = (row.get("geometry_file") or "").strip()
            pisos_raw = (row.get("pisos") or "").strip()
            upsert_review(
                record_id,
                status,
                entity_type=(row.get("entity_type") or "area").strip() or "area",
                codigo=(row.get("codigo") or "").strip() or None,
                nombre=(row.get("nombre") or "").strip() or None,
                sede=(row.get("sede") or "").strip() or None,
                tipo=(row.get("tipo") or "").strip() or None,
                material=(row.get("material") or "").strip() or None,
                acceso=(row.get("acceso") or "").strip() or None,
                uso=(row.get("uso") or "").strip() or None,
                pisos=int(pisos_raw) if pisos_raw else None,
                ascensor=_parse_bool(row.get("ascensor")),
                accesible=_parse_bool(row.get("accesible")),
                techado=_parse_bool(row.get("techado")),
                evidence=(row.get("evidence") or "").strip() or None,
                verified_at=(row.get("verified_at") or "").strip() or None,
                notes=(row.get("notes") or "").strip() or None,
                reviewer=(row.get("reviewer") or "").strip() or None,
                osm_origin=(row.get("osm_origin") or "").strip() or None,
                geometry_file=Path(geom_file) if geom_file else None,
                manifest_path=manifest_path,
            )
            imported += 1
    return imported


def _flatten_for_qgis(feature):
    p = feature["properties"]
    rev = p.get("_review", {})
    return {
        "type": "Feature",
        "id": feature.get("id"),
        "properties": {
            "osm_id": p.get("@id"),
            "name": p.get("name"),
            "leisure": p.get("leisure"),
            "sport": p.get("sport"),
            "surface": p.get("surface"),
            "access": p.get("access"),
            "operator": p.get("operator"),
            "building": p.get("building"),
            "source": p.get("source"),
            "status": rev.get("status", "pendiente"),
            "candidate": bool(rev.get("candidate", False)),
            "reason": rev.get("reason", ""),
        },
        "geometry": feature["geometry"],
    }


def _build_local_preview_html(candidates_fc: dict, named_pending_fc: dict) -> str:
    cand_json = json.dumps(candidates_fc, ensure_ascii=False)
    named_json = json.dumps(named_pending_fc, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Previsualización interna de candidatos — SIG Deportivo UAGRM (NO PUBLICADO)</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <style>
    body {{ margin: 0; font-family: system-ui, sans-serif; color: #1e293b; background: #f8fafc; }}
    .banner {{ background: #991b1b; color: #fff; padding: 12px 18px; font-weight: 700; font-size: 13px; }}
    .sub {{ background: #fef2f2; color: #7f1d1d; padding: 8px 18px; font-size: 12px; border-bottom: 1px solid #fecaca; }}
    #map {{ height: calc(100vh - 88px); width: 100%; }}
  </style>
</head>
<body>
  <div class="banner">HERRAMIENTA DE TRABAJO INTERNA — CANDIDATOS SIN VERIFICAR (NO PUBLICADO COMO DATOS OFICIALES UAGRM)</div>
  <div class="sub">Grupo 18 · Solo inspección y validación de campo. Para confirmar un elemento registrar evidencia en GIS/data/review/review_manifest.json vía scripts/review.py.</div>
  <div id="map"></div>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const candidates = {cand_json};
    const namedPending = {named_json};
    const map = L.map('map').setView([-17.775, -63.19], 14);
    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
      attribution: '&copy; OpenStreetMap contributors (ODbL)'
    }}).addTo(map);
    function popupText(p) {{
      const lines = [
        'OSM ID: ' + (p.osm_id || 'N/A'),
        'Nombre OSM: ' + (p.name || 'Sin nombre'),
        'Leisure: ' + (p.leisure || '-'),
        'Sport: ' + (p.sport || '-'),
        'Operador: ' + (p.operator || '-'),
        'Estado: ' + (p.status || 'pendiente'),
        'Motivo: ' + (p.reason || '-')
      ];
      const pre = document.createElement('pre');
      pre.style.margin = '0';
      pre.style.fontFamily = 'inherit';
      pre.style.whiteSpace = 'pre-wrap';
      pre.textContent = lines.join('\\n');
      return pre;
    }}
    const candLayer = L.geoJSON(candidates, {{
      style: {{ color: '#dc2626', weight: 3, fillOpacity: 0.3 }},
      pointToLayer: (_, ll) => L.circleMarker(ll, {{ radius: 9, color: '#dc2626', fillColor: '#f87171', fillOpacity: 0.8 }}),
      onEachFeature: (f, l) => l.bindPopup(popupText(f.properties))
    }}).addTo(map);
    const namedLayer = L.geoJSON(namedPending, {{
      style: {{ color: '#d97706', weight: 2, dashArray: '4 4', fillOpacity: 0.2 }},
      pointToLayer: (_, ll) => L.circleMarker(ll, {{ radius: 6, color: '#d97706', fillColor: '#fbbf24', fillOpacity: 0.7 }}),
      onEachFeature: (f, l) => l.bindPopup(popupText(f.properties))
    }});
    L.control.layers(null, {{
      'Candidatos nominales UAGRM (pendientes)': candLayer,
      'Otros elementos OSM con nombre (pendientes)': namedLayer
    }}, {{ collapsed: false }}).addTo(map);
    if (candLayer.getBounds().isValid()) {{
      map.fitBounds(candLayer.getBounds().pad(0.4), {{ maxZoom: 16 }});
    }}
  </script>
</body>
</html>
"""


def prepare_qgis_work(
    classified_path=ROOT / "data/processed/classified.geojson",
    work_dir=QGIS_WORK_DIR,
):
    data = read(classified_path)
    pending = [
        _flatten_for_qgis(f)
        for f in data["features"]
        if f["properties"].get("_review", {}).get("status", "pendiente") == "pendiente"
    ]
    candidates = [f for f in pending if f["properties"]["candidate"]]
    named_pending = [
        f for f in pending if f["properties"].get("name") and not f["properties"]["candidate"]
    ]
    polys = [f for f in pending if f["geometry"]["type"] in {"Polygon", "MultiPolygon"}]
    points = [f for f in pending if f["geometry"]["type"] == "Point"]
    lines = [f for f in pending if f["geometry"]["type"] == "LineString"]

    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    cand_fc = collection(candidates, data)
    named_fc = collection(named_pending, data)
    write(work_dir / "candidates_work.geojson", cand_fc)
    write(work_dir / "pending_polygons_work.geojson", collection(polys, data))
    write(work_dir / "pending_points_work.geojson", collection(points, data))
    write(work_dir / "pending_lines_work.geojson", collection(lines, data))

    template_fields = [
        "record_id",
        "osm_name",
        "osm_leisure",
        "osm_sport",
        "osm_geom_type",
        "candidate",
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
    ]
    template_rows = []
    for f in candidates + named_pending:
        p = f["properties"]
        template_rows.append(
            {
                "record_id": p["osm_id"],
                "osm_name": p.get("name") or "",
                "osm_leisure": p.get("leisure") or "",
                "osm_sport": p.get("sport") or "",
                "osm_geom_type": f["geometry"]["type"],
                "candidate": "S" if p["candidate"] else "N",
                "status": "pendiente",
                "entity_type": "edificio" if p.get("building") else "area",
                "codigo": "",
                "nombre": p.get("name") or "",
                "sede": "",
                "tipo": "",
                "material": "",
                "acceso": "",
                "evidence": "",
                "verified_at": "",
                "notes": "",
                "reviewer": "",
                "osm_origin": p["osm_id"],
                "geometry_file": "",
            }
        )
    with (work_dir / "review_template.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=template_fields)
        w.writeheader()
        w.writerows(template_rows)

    preview_path = REVIEW_DIR / "preview_candidatos_trabajo.html"
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    preview_path.write_text(_build_local_preview_html(cand_fc, named_fc), encoding="utf-8")

    return {
        "work_dir": str(work_dir),
        "candidates": len(candidates),
        "pending_polygons": len(polys),
        "pending_points": len(points),
        "pending_lines": len(lines),
        "template_rows": len(template_rows),
        "preview_html": str(preview_path),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Gestión de revisiones humanas y capas de trabajo QGIS/ArcMap (Grupo 18)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Inicializa review_manifest.json sin sobrescribir revisiones existentes.")

    p_set = sub.add_parser("set", help="Registra o actualiza la revisión de una instalación.")
    p_set.add_argument("--id", required=True, dest="record_id", help="OSM ID (ej. node/4062511758) o survey/<id>")
    p_set.add_argument("--status", required=True, choices=sorted(VALID_STATUSES))
    p_set.add_argument("--entity-type", default="area", choices=sorted(VALID_ENTITY_TYPES))
    p_set.add_argument("--codigo")
    p_set.add_argument("--nombre")
    p_set.add_argument("--sede")
    p_set.add_argument("--tipo")
    p_set.add_argument("--material")
    p_set.add_argument("--acceso", choices=["publico", "restringido"])
    p_set.add_argument("--uso")
    p_set.add_argument("--pisos", type=int)
    p_set.add_argument("--ascensor")
    p_set.add_argument("--accesible")
    p_set.add_argument("--techado")
    p_set.add_argument("--evidence")
    p_set.add_argument("--verified-at")
    p_set.add_argument("--notes")
    p_set.add_argument("--reviewer")
    p_set.add_argument("--osm-origin")
    p_set.add_argument("--geometry-file", type=Path)

    p_list = sub.add_parser("list", help="Lista revisiones humanas registradas.")
    p_list.add_argument("--status", choices=sorted(VALID_STATUSES))

    p_csv = sub.add_parser("import-csv", help="Importa revisiones desde CSV sin borrar otras entradas.")
    p_csv.add_argument("--input", required=True, type=Path)

    sub.add_parser("prepare-qgis", help="Genera capas de trabajo QGIS/ArcMap y previsualización interna.")

    args = parser.parse_args()
    if args.command == "init":
        print(json.dumps(init_manifest(), ensure_ascii=False, indent=2))
    elif args.command == "set":
        entry = upsert_review(
            args.record_id,
            args.status,
            entity_type=args.entity_type,
            codigo=args.codigo,
            nombre=args.nombre,
            sede=args.sede,
            tipo=args.tipo,
            material=args.material,
            acceso=args.acceso,
            uso=args.uso,
            pisos=args.pisos,
            ascensor=_parse_bool(args.ascensor),
            accesible=_parse_bool(args.accesible),
            techado=_parse_bool(args.techado),
            evidence=args.evidence,
            verified_at=args.verified_at,
            notes=args.notes,
            reviewer=args.reviewer,
            osm_origin=args.osm_origin,
            geometry_file=args.geometry_file,
        )
        print(json.dumps(entry, ensure_ascii=False, indent=2))
    elif args.command == "list":
        manifest = load_review_manifest()
        rows = list(manifest["reviews"].values())
        if args.status:
            rows = [r for r in rows if r.get("status") == args.status]
        print(json.dumps({"count": len(rows), "reviews": rows}, ensure_ascii=False, indent=2))
    elif args.command == "import-csv":
        count = import_reviews_csv(args.input)
        print(json.dumps({"imported": count}, ensure_ascii=False))
    elif args.command == "prepare-qgis":
        print(json.dumps(prepare_qgis_work(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

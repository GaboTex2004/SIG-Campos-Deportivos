"""Modo de trabajo local de solo lectura sobre archivos GeoJSON derivados del módulo GIS.

Nunca se habilita en producción (protegido por use_local_geojson()).
Diferencia estrictamente instalaciones confirmadas, candidatos pendientes y descartados.
"""

import csv
import json
import re
import unicodedata
from pathlib import Path
from fastapi import HTTPException
from app.core.config import settings
from app.core.errors import unavailable
from app.modules.infrastructure.schemas import (
    DEPORTE_TO_SPORT,
    Filters,
    normalize_deporte,
    parse_bbox,
)

VALID_OSM_ID_RE = re.compile(r"^(node|way|relation)/[0-9]+$")

SEDE_CODE_HINTS = (
    ("campus universitario", "CAMPUS"),
    ("ciudadela universitaria", "CU"),
    ("ciudad universitaria", "CU"),
    ("vallecito", "VALLECITO"),
    ("museo", "MUSEO"),
)

SEDE_NAMES = {
    "CAMPUS": "Campus Universitario",
    "CU": "Ciudadela Universitaria UAGRM",
    "VALLECITO": "UAGRM El Vallecito",
    "MUSEO": "Museo de Historia Natural",
}

SEDE_SYNONYMS = {
    "CU": ("cu", "ciudad universitaria", "ciudadela universitaria"),
    "CAMPUS": ("campus", "campus universitario"),
    "VALLECITO": ("vallecito", "el vallecito"),
    "MUSEO": ("museo",),
}

SPORT_LABELS_ES = {
    "soccer": "fútbol",
    "futsal": "fútbol de salón",
    "basketball": "básquet",
    "volleyball": "voleibol",
    "multi": "multideportivo",
    "tennis": "tenis",
    "padel": "pádel",
    "running": "atletismo",
    "fitness": "ejercicio",
    "racquet": "raquetbol",
    "swimming_pool": "natación",
}

CATEGORY_BY_LEISURE = {
    "pitch": ("CANCHA", "Cancha deportiva"),
    "swimming_pool": ("PISCINA", "Piscina"),
    "stadium": ("ESTADIO", "Estadio"),
    "sports_centre": ("CENTRO_DEPORTIVO", "Centro deportivo"),
    "track": ("PISTA", "Pista deportiva"),
    "fitness_station": ("ESTACION_FITNESS", "Estación de ejercicio"),
}

MANUAL_TYPE_CATALOG = {
    "CANCHA_FUTBOL": ("CANCHA", "Cancha deportiva", "CANCHA_FUTBOL", "Cancha de fútbol"),
    "CANCHA_MULTIPLE": ("CANCHA", "Cancha deportiva", "CANCHA_MULTIPLE", "Cancha múltiple"),
    "ESTADIO": ("ESTADIO", "Estadio", "ESTADIO", "Estadio"),
    "CENTRO_DEPORTIVO": ("CENTRO_DEPORTIVO", "Centro deportivo", "CENTRO_DEPORTIVO", "Centro deportivo"),
    "ESTACION_FITNESS": ("ESTACION_FITNESS", "Estación de ejercicio", "ESTACION_FITNESS", "Estación de ejercicio"),
    "PISTA_ATLETISMO": ("PISTA", "Pista deportiva", "PISTA_ATLETISMO", "Pista de atletismo"),
    "PISTA": ("PISTA", "Pista deportiva", "PISTA", "Pista deportiva"),
    "PISCINA": ("PISCINA", "Piscina", "PISCINA", "Piscina"),
    "EDIFICIO_DEPORTIVO": ("EDIFICIO_DEPORTIVO", "Edificio deportivo", "EDIFICIO_DEPORTIVO", "Edificio deportivo"),
}

SEARCH_SYNONYMS = {
    "soccer": ("futbol", "soccer"),
    "futsal": ("futsal", "futbol sala", "futbol de salon"),
    "basketball": ("basquet", "basquetbol", "baloncesto", "basketball"),
    "swimming_pool": ("piscina", "natacion", "swimming_pool", "swimming"),
    "volleyball": ("voleibol", "voley", "volleyball"),
    "multi": ("multi", "multideportivo", "polifuncional", "cancha multiple"),
    "stadium": ("estadio", "stadium"),
    "tennis": ("tenis", "tennis"),
    "running": ("atletismo", "pista de atletismo", "running", "track"),
    "fitness": ("ejercicio", "entrenamiento", "fitness", "calistenia"),
}

LAYER_DEFAULT_COLORS = {
    "area": "#1A7F37",
    "edificio": "#1D4ED8",
    "punto_interes": "#24292F",
    "via": "#A0522D",
    "candidato_pendiente": "#D97706",
    "digitalizacion_pendiente": "#C2410C",
    "limite_candidato": "#6D28D9",
}


def _norm(value: str) -> str:
    cleaned = (
        unicodedata.normalize("NFD", value or "")
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )
    return re.sub(r"\s+", " ", cleaned).strip()


def _infer_sede_code(name: str | None) -> str | None:
    if not name:
        return None
    low = _norm(name)
    for hint, code in SEDE_CODE_HINTS:
        if hint in low:
            return code
    return None


def _parse_sports(sport_raw: str | None) -> list[str]:
    if not sport_raw:
        return []
    out = []
    for part in str(sport_raw).split(";"):
        s = part.strip().lower()
        if s and s not in out:
            out.append(s)
    return out


def _candidate_descriptive_label(leisure: str | None, sports: list[str], registered_name: str | None) -> str:
    if registered_name:
        return registered_name
    if leisure == "swimming_pool":
        return "Piscina — candidato OSM"
    if leisure == "stadium":
        return "Estadio — candidato OSM"
    if leisure == "sports_centre":
        return "Centro deportivo — candidato OSM"
    if leisure == "track":
        return "Pista deportiva — candidato OSM"
    if leisure == "fitness_station":
        return "Estación de ejercicio — candidato OSM"
    if leisure == "pitch":
        if len(sports) == 1:
            sp = sports[0]
            if sp == "multi":
                return "Cancha multideportiva — candidato OSM"
            sp_es = SPORT_LABELS_ES.get(sp, sp)
            return f"Cancha de {sp_es} — candidato OSM"
        if len(sports) > 1:
            sp_list = ", ".join(SPORT_LABELS_ES.get(s, s) for s in sports)
            return f"Cancha múltiple ({sp_list}) — candidato OSM"
        return "Cancha deportiva — candidato OSM"
    return "Instalación deportiva — candidato OSM"


def _read_json(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        unavailable(
            "GIS_FILES_INVALID",
            f"Archivo GIS local inválido o ilegible: {path.name}.",
        )


def _iter_coords(coords):
    if not coords:
        return
    if isinstance(coords[0], (int, float)):
        yield coords[0], coords[1]
    else:
        for item in coords:
            yield from _iter_coords(item)


def _feature_bbox(geom: dict) -> list[float] | None:
    pts = list(_iter_coords(geom.get("coordinates", [])))
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return [round(min(xs), 6), round(min(ys), 6), round(max(xs), 6), round(max(ys), 6)]


def _intersects_bbox(geom: dict, bbox_tuple: tuple[float, float, float, float]) -> bool:
    fb = _feature_bbox(geom)
    if not fb:
        return False
    west, south, east, north = bbox_tuple
    return not (fb[2] < west or fb[0] > east or fb[3] < south or fb[1] > north)


def _search_corpus(props: dict) -> str:
    parts = [
        props.get("nombre") or "",
        props.get("nombre_registrado") or "",
        props.get("codigo") or "",
        props.get("record_id") or "",
        props.get("osm_id") or "",
        " ".join(props.get("osm_refs") or []),
        " ".join(props.get("fuentes_relacionadas") or []),
        props.get("tipo") or "",
        props.get("tipo_nombre") or "",
        props.get("categoria") or "",
        props.get("categoria_nombre") or "",
        props.get("origen_datos_nombre") or "",
        props.get("sede") or "",
        props.get("sport") or "",
        props.get("leisure") or "",
        props.get("operator") or "",
        props.get("material") or "",
        " ".join(props.get("alias") or []),
    ]
    sede = props.get("sede")
    if sede in SEDE_SYNONYMS:
        parts.extend(SEDE_SYNONYMS[sede])
    else:
        parts.append(props.get("sede_nombre") or "")
        parts.append(props.get("boundary_ref") or "")
    for sp in props.get("sports") or []:
        parts.append(sp)
        if sp in SEARCH_SYNONYMS:
            parts.extend(SEARCH_SYNONYMS[sp])
    leisure = props.get("leisure")
    if leisure in SEARCH_SYNONYMS:
        parts.extend(SEARCH_SYNONYMS[leisure])
    return _norm(" ".join(str(x) for x in parts if x))


def _filter_features(features: list[dict], filters: Filters) -> list[dict]:
    bbox_tuple = parse_bbox(filters.bbox)
    tokens = [t for t in _norm(filters.q).split(" ") if t]
    fuente_filter = (filters.fuente or "").strip().lower()
    out = []
    for f in features:
        p = f.get("properties", {})
        if fuente_filter == "conciliado":
            if p.get("estado_verificacion") == "pendiente" and p.get("reconciliado_unico") is False:
                continue
        elif fuente_filter in {"osm", "digitalizacion_manual", "levantamiento_campo", "institucional"}:
            if (p.get("origen_datos") or "osm") != fuente_filter:
                continue
        if filters.sede and (p.get("sede") or "") != filters.sede:
            continue
        if filters.tipo and (p.get("tipo") or "") != filters.tipo:
            continue
        if filters.deporte:
            wanted_code = normalize_deporte(filters.deporte)
            wanted_sport = DEPORTE_TO_SPORT.get(
                wanted_code, str(filters.deporte).strip().lower()
            )
            sports = {
                str(s).strip().lower() for s in (p.get("sports") or []) if str(s).strip()
            }
            raw_sport = str(p.get("sport") or "").lower()
            sports.update(
                part.strip() for part in raw_sport.split(";") if part.strip()
            )
            if wanted_sport not in sports:
                continue
        if tokens:
            corpus = _search_corpus(p)
            if not all(tok in corpus for tok in tokens):
                continue
        if bbox_tuple and not _intersects_bbox(f.get("geometry", {}), bbox_tuple):
            continue
        out.append(f)
    return out


def _gis_root() -> Path:
    root = Path(settings.gis_data_dir)
    if not root.exists():
        unavailable(
            "GIS_FILES_MISSING",
            "Directorio de datos GIS locales no disponible. Verifica el volumen de solo lectura y ejecuta el pipeline GIS.",
        )
    return root


def _is_valid_osm_id(value: str | None) -> bool:
    return isinstance(value, str) and bool(VALID_OSM_ID_RE.fullmatch(value.strip()))


def _load_review_entries(root: Path) -> dict[str, dict]:
    manifest = _read_json(root / "review/review_manifest.json")
    if not isinstance(manifest, dict):
        return {}
    reviews = manifest.get("reviews", {})
    if not isinstance(reviews, dict):
        return {}
    return {k: v for k, v in reviews.items() if isinstance(v, dict)}


def _load_review_statuses(root: Path) -> dict[str, str]:
    return {
        k: str(v.get("status", "pendiente"))
        for k, v in _load_review_entries(root).items()
    }


def _load_transformed_area_index(root: Path) -> dict[str, tuple[float | None, str | None]]:
    data = _read_json(root / "processed/transformed_pending.geojson")
    if not data or not isinstance(data.get("features"), list):
        return {}
    out: dict[str, tuple[float | None, str | None]] = {}
    for feat in data["features"]:
        p = feat.get("properties", {})
        rec_id = p.get("@id") or feat.get("id")
        norm = p.get("_normalized", {})
        if rec_id and isinstance(norm, dict):
            area_val = norm.get("area_m2_preliminar")
            method = norm.get("area_metodo_preliminar")
            if isinstance(area_val, (int, float)):
                out[str(rec_id)] = (float(area_val), str(method) if method else "EPSG:32720 (preliminar)")
    return out


def _load_digitized_summary(root: Path) -> dict[str, dict]:
    csv_path = root / "review/digitized/campus_modulos_15_resumen.csv"
    if not csv_path.exists():
        return {}
    out: dict[str, dict] = {}
    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                code = (row.get("codigo") or "").strip()
                if not code:
                    continue
                area_raw = (row.get("area_m2") or "").strip()
                try:
                    area_num = float(area_raw) if area_raw else None
                except ValueError:
                    area_num = None
                out[code] = {
                    "area_m2": area_num,
                    "osm_match": (row.get("osm_match") or "").strip() or None,
                    "archivo": (row.get("archivo") or "").strip() or None,
                }
    except OSError:
        return {}
    return out


def _load_reconciliation_index(
    root: Path,
    review_entries: dict[str, dict],
    digitized_summary: dict[str, dict],
) -> tuple[dict[str, list[str]], dict[str, str], dict[str, str]]:
    manual_to_osm: dict[str, set[str]] = {}
    osm_to_manual: dict[str, str] = {}
    manual_rel: dict[str, str] = {}

    def link(code: str | None, osm_ref: str | None):
        if not code or not _is_valid_osm_id(osm_ref):
            return
        ref = osm_ref.strip()
        manual_to_osm.setdefault(code, set()).add(ref)
        osm_to_manual.setdefault(ref, code)

    # 1) Explicit osm_origin recorded in review_manifest.json (e.g., CU-ESTADIO01 -> node/4062511758)
    for rec_id, entry in review_entries.items():
        if entry.get("source_type") == "manual_survey" or rec_id.startswith("survey/"):
            code = entry.get("codigo") or rec_id.removeprefix("survey/")
            link(code, entry.get("osm_origin"))

    # 2) Declared summary CSV matches
    for code, info in digitized_summary.items():
        link(code, info.get("osm_match"))

    # 3) Computed geometric reconciliation report (only strong matches: coincide / solapa_principal)
    rec_report = _read_json(root / "review/digitized/osm_reconciliation_report.json")
    if isinstance(rec_report, dict):
        for rec in rec_report.get("records", []):
            code = rec.get("codigo")
            best = rec.get("best_match") or {}
            rel = best.get("relationship")
            if code and rel:
                manual_rel[code] = str(rel)
            if code and rel in {"coincide", "solapa_principal"}:
                link(code, best.get("osm_id"))

    return (
        {k: sorted(v) for k, v in manual_to_osm.items()},
        osm_to_manual,
        manual_rel,
    )


def _manual_classification(entity_type: str, tipo_raw: str | None) -> tuple[str, str, str, str]:
    if entity_type == "edificio":
        return MANUAL_TYPE_CATALOG["EDIFICIO_DEPORTIVO"]
    if tipo_raw and tipo_raw in MANUAL_TYPE_CATALOG:
        return MANUAL_TYPE_CATALOG[tipo_raw]
    if entity_type == "punto_interes":
        return ("PUNTO_INTERES", "Acceso / Punto de interés", tipo_raw or "ENTRADA", "Acceso / Punto de interés")
    if entity_type == "via":
        return ("VIA", "Sendero / Vía", tipo_raw or "SENDERO", "Sendero / Vía")
    return ("CANCHA", "Cancha deportiva", tipo_raw or "CANCHA_MULTIPLE", "Cancha deportiva")


def _load_confirmed_by_layer(root: Path) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {
        "area": [],
        "edificio": [],
        "punto_interes": [],
        "via": [],
    }
    data = _read_json(root / "processed/transformed_confirmed.geojson")
    if data is None:
        data = _read_json(root / "processed/confirmed.geojson")
    if not data or not isinstance(data.get("features"), list):
        return grouped

    for feat in data["features"]:
        props = feat.get("properties", {})
        rev = props.get("_review", {})
        # Strictly exclude unconfirmed or discarded records from official layers
        if rev.get("status") != "confirmado" or not rev.get("evidence"):
            continue
        norm = props.get("_normalized", {})
        layer = norm.get("entity_type") or rev.get("entity_type") or "area"
        if layer not in grouped:
            continue
        rec_id = str(props.get("@id") or feat.get("id") or "")
        codigo = norm.get("codigo") or rev.get("codigo") or rec_id
        raw_osm = rev.get("osm_origin") or props.get("@id")
        valid_osm = raw_osm if _is_valid_osm_id(raw_osm) else None
        is_manual = rev.get("source_type") == "manual_survey" or rec_id.startswith("survey/")
        tipo_code = norm.get("tipo_propuesto") or rev.get("tipo") or (
            "EDIFICIO_DEPORTIVO" if layer == "edificio" else None
        )
        sede_code = norm.get("sede") or rev.get("sede")
        grouped[layer].append(
            {
                "type": "Feature",
                "id": str(codigo),
                "geometry": feat["geometry"],
                "properties": {
                    "layer": layer,
                    "entity_type": layer,
                    "estado_verificacion": "confirmado",
                    "es_nombre_oficial": True,
                    "codigo": str(codigo),
                    "record_id": rec_id or str(codigo),
                    "osm_id": valid_osm,
                    "osm_url": f"https://www.openstreetmap.org/{valid_osm}" if valid_osm else None,
                    "origen_datos": "levantamiento_campo" if is_manual else "osm",
                    "origen_datos_nombre": (
                        "Levantamiento verificado Grupo 18"
                        if is_manual
                        else "OpenStreetMap (ODbL) + verificación Grupo 18"
                    ),
                    "reconciliado_unico": True,
                    "geom_type": feat["geometry"]["type"],
                    "nombre": norm.get("nombre") or rev.get("nombre") or props.get("name"),
                    "nombre_registrado": norm.get("nombre") or rev.get("nombre") or props.get("name"),
                    "sede": sede_code,
                    "sede_nombre": SEDE_NAMES.get(sede_code, sede_code) if sede_code else None,
                    "tipo": tipo_code,
                    "categoria": "DEPORTIVO" if layer in {"area", "edificio"} else layer.upper(),
                    "categoria_nombre": (
                        "Campo deportivo"
                        if layer == "area"
                        else "Edificio deportivo"
                        if layer == "edificio"
                        else "Acceso / Punto"
                        if layer == "punto_interes"
                        else "Sendero / Vía"
                    ),
                    "sports": (
                        list(norm.get("sports") or [])
                        or _parse_sports(props.get("sport"))
                    ),
                    "color": LAYER_DEFAULT_COLORS[layer],
                    "material": norm.get("material") or rev.get("material"),
                    "superficie": norm.get("material") or rev.get("material"),
                    "acceso": norm.get("acceso") or rev.get("acceso"),
                    "uso": norm.get("uso") or rev.get("uso"),
                    "pisos": norm.get("pisos") or rev.get("pisos"),
                    "ascensor": norm.get("ascensor"),
                    "accesible": norm.get("accesible"),
                    "techado": norm.get("techado"),
                    "nota": norm.get("nota") or rev.get("notes"),
                    "area_m2": norm.get("area_m2"),
                    "area_m2_preliminar": norm.get("area_m2_preliminar"),
                    "longitud_m": norm.get("longitud_m"),
                    "verificado_en": rev.get("verified_at"),
                    "evidencia": rev.get("evidence"),
                    "procedencia": (
                        "Levantamiento verificado Grupo 18"
                        if is_manual
                        else "OpenStreetMap (ODbL) + verificación Grupo 18"
                    ),
                    "grupo_id": norm.get("grupo_id", 18),
                },
            }
        )
    return grouped


def _load_pending_candidates(root: Path, review_entries: dict[str, dict]) -> tuple[list[dict], int]:
    # Fuente canónica unificada (mismos códigos, nombres, deportes, sedes y áreas WGS84 Geod que ArcGIS)
    canonical_origin = _read_json(root / "canonical/canonical_origin_records.geojson")
    if canonical_origin and isinstance(canonical_origin.get("features"), list):
        discarded_count = 0
        pending_out: list[dict] = []
        for feat in canonical_origin["features"]:
            p = feat.get("properties", {})
            rec_id = str(p.get("record_id") or p.get("osm_id") or feat.get("id") or "")
            rev = review_entries.get(rec_id, {})
            status = str(rev.get("status") or p.get("estado_verificacion") or "pendiente")
            if status == "descartado":
                discarded_count += 1
                continue
            if status == "confirmado":
                continue
            pending_out.append(feat)
        return pending_out, discarded_count

    spatial = _read_json(root / "review/qgis_work/spatial_candidates_work.geojson")
    nominal = _read_json(root / "processed/candidates.geojson")
    if spatial is None and nominal is None:
        return [], 0

    transformed_areas = _load_transformed_area_index(root)
    digitized_summary = _load_digitized_summary(root)
    manual_to_osm, osm_to_manual, manual_rel = _load_reconciliation_index(
        root, review_entries, digitized_summary
    )

    by_record_id: dict[str, dict] = {}
    discarded_count = 0

    source_list = (spatial.get("features", []) if spatial else []) + (
        nominal.get("features", []) if nominal else []
    )

    for feat in source_list:
        p = feat.get("properties", {})
        rec_id = str(p.get("osm_id") or p.get("@id") or feat.get("id") or "")
        if not rec_id or rec_id in by_record_id:
            continue

        manifest_rev = review_entries.get(rec_id, {})
        inline_rev = p.get("_review") if isinstance(p.get("_review"), dict) else {}
        rev = {**inline_rev, **manifest_rev}

        status = (
            rev.get("status")
            or p.get("review_status")
            or "pendiente"
        )
        if status == "descartado":
            discarded_count += 1
            continue
        if status == "confirmado":
            continue

        geom_type = feat.get("geometry", {}).get("type")
        is_manual = (
            rev.get("source_type") == "manual_survey"
            or rec_id.startswith("survey/")
        )

        if is_manual:
            codigo = str(rev.get("codigo") or rec_id.removeprefix("survey/"))
            entity_type = str(rev.get("entity_type") or "area")
            sede_code = rev.get("sede") or _infer_sede_code(p.get("boundary_ref"))
            sede_nombre = SEDE_NAMES.get(sede_code, sede_code) if sede_code else None
            cat_code, cat_label, tipo_code, tipo_label = _manual_classification(
                entity_type, rev.get("tipo")
            )
            review_sports = rev.get("sports")
            sports = (
                [str(s).strip().lower() for s in review_sports if str(s).strip()]
                if isinstance(review_sports, list) and review_sports
                else _parse_sports(p.get("sport"))
            )
            sport_raw = ";".join(sports) if sports else None
            registered_name = rev.get("nombre") or p.get("name") or codigo
            display_name = str(registered_name)

            area_prelim = None
            area_method = None
            if geom_type in {"Polygon", "MultiPolygon"}:
                if rec_id in transformed_areas:
                    area_prelim, area_method = transformed_areas[rec_id]
                elif codigo in digitized_summary and digitized_summary[codigo].get("area_m2") is not None:
                    area_prelim = digitized_summary[codigo]["area_m2"]
                    area_method = "WGS84 Geod (digitalización)"
                elif isinstance(p.get("area_m2_preliminar"), (int, float)):
                    area_prelim = float(p["area_m2_preliminar"])
                    area_method = p.get("area_metodo") or "preliminar"

            osm_refs = manual_to_osm.get(codigo, [])
            fuentes_rel = [rec_id, *osm_refs]
            rel_kind = manual_rel.get(codigo)
            if codigo == "CAMPUS-POLI01":
                concil_estado = "conflicto_osm_municipal"
                alerta = (
                    "Conflicto con OSM way/310141580 ('Cancha Municipal', operator=gobierno); "
                    "requiere evidencia institucional antes de confirmar"
                )
            elif len(osm_refs) >= 2:
                concil_estado = "conciliado_multipunto_osm"
                alerta = "Consolida punto y polígono OSM en un solo registro sin duplicar superficie"
            elif len(osm_refs) == 1:
                concil_estado = f"conciliado_osm_{rel_kind or 'match'}"
                alerta = None
            else:
                concil_estado = "solo_digitalizacion"
                alerta = "Sin polígono equivalente en OSM; verificar en campo con evidencia"

            if len(osm_refs) >= 2:
                concil_motivo = (
                    f"Geometría poligonal digitalizada ({rec_id}) conciliada con "
                    f"{', '.join(osm_refs)} en un único código ({codigo}); superficies no sumadas."
                )
            elif len(osm_refs) == 1:
                concil_motivo = (
                    f"Geometría digitalizada ({rec_id}) asociada referencialmente a "
                    f"OSM {osm_refs[0]} ({rel_kind or 'coincide'}); se conserva un solo registro."
                )
            else:
                concil_motivo = (
                    f"Geometría digitalizada manualmente ({rec_id}) sin equivalente poligonal en OSM."
                )

            by_record_id[rec_id] = {
                "type": "Feature",
                "id": rec_id,
                "geometry": feat["geometry"],
                "properties": {
                    "layer": "candidato_pendiente",
                    "entity_type": entity_type,
                    "estado_verificacion": "pendiente",
                    "es_nombre_oficial": False,
                    "codigo": codigo,
                    "record_id": rec_id,
                    "osm_id": None,
                    "osm_url": None,
                    "osm_refs": osm_refs,
                    "fuentes_relacionadas": fuentes_rel,
                    "origen_datos": "digitalizacion_manual",
                    "origen_datos_nombre": "Digitalización manual (Google Earth Pro)",
                    "reconciliado_unico": True,
                    "conciliacion_codigo": codigo,
                    "conciliacion_estado": concil_estado,
                    "conciliacion_motivo": concil_motivo,
                    "alerta_revision": alerta,
                    "geom_type": geom_type,
                    "nombre": display_name,
                    "nombre_registrado": registered_name,
                    "sede": sede_code,
                    "sede_nombre": sede_nombre,
                    "categoria": cat_code,
                    "categoria_nombre": cat_label,
                    "tipo": tipo_code,
                    "tipo_nombre": tipo_label,
                    "sports": sports,
                    "sports_es": [SPORT_LABELS_ES.get(s, s) for s in sports],
                    "color": LAYER_DEFAULT_COLORS["digitalizacion_pendiente"],
                    "leisure": None,
                    "sport": sport_raw,
                    "building": "yes" if entity_type == "edificio" else None,
                    "material": rev.get("material"),
                    "superficie": rev.get("material"),
                    "acceso": rev.get("acceso"),
                    "uso": rev.get("uso"),
                    "nota": rev.get("notes"),
                    "operator": None,
                    "source": "Google Earth Pro (digitalización Grupo 18)",
                    "source_file": rev.get("geometry_file"),
                    "area_m2_preliminar": area_prelim,
                    "area_metodo": area_method,
                    "spatial_rel": "digitalizacion_manual",
                    "distance_m": 0.0,
                    "boundary_ref": sede_nombre,
                    "procedencia": (
                        "Digitalización manual Grupo 18 (Google Earth Pro) — "
                        "pendiente de verificación de campo y revisión de redistribución"
                    ),
                    "grupo_id": rev.get("grupo_id", 18),
                },
            }
            continue

        # OSM candidate record
        valid_osm = rec_id if _is_valid_osm_id(rec_id) else None
        boundary_ref = p.get("boundary_ref")
        sede_code = rev.get("sede") or _infer_sede_code(boundary_ref)
        sede_nombre = SEDE_NAMES.get(sede_code, boundary_ref) if sede_code else boundary_ref
        leisure = p.get("leisure")
        review_sports = rev.get("sports")
        sports = (
            [str(s).strip().lower() for s in review_sports if str(s).strip()]
            if isinstance(review_sports, list) and review_sports
            else _parse_sports(p.get("sport"))
        )
        sport_raw = ";".join(sports) if sports else p.get("sport")
        cat_code, cat_label = CATEGORY_BY_LEISURE.get(
            leisure or "", ("OTRO_DEPORTIVO", "Instalación deportiva")
        )
        registered_name = rev.get("nombre") or p.get("name") or None
        display_name = _candidate_descriptive_label(leisure, sports, registered_name)
        area_prelim = p.get("area_m2_preliminar")
        # Strictly null for points/lines — never 0 m²
        if geom_type not in {"Polygon", "MultiPolygon"}:
            area_prelim = None

        matched_manual_code = osm_to_manual.get(valid_osm) if valid_osm else None
        if matched_manual_code:
            reconciled_unique = False
            concil_code = matched_manual_code
            concil_estado = "solapado_por_digitalizacion"
            concil_motivo = (
                f"Coincide espacialmente con {matched_manual_code} (survey/{matched_manual_code}); "
                "se conserva íntegro en vista OSM y se evita duplicarlo en el inventario conciliado."
            )
            fuentes_rel = [valid_osm, f"survey/{matched_manual_code}"]
            alerta = f"Representa el mismo espacio que {matched_manual_code} (no duplicar superficie)"
        else:
            reconciled_unique = True
            concil_code = valid_osm or rec_id
            fuentes_rel = [valid_osm or rec_id]
            spatial_rel = p.get("spatial_rel") or "nominal"
            if leisure == "swimming_pool" and spatial_rel == "cercano":
                concil_estado = "probable_privada_externa"
                concil_motivo = "Polígono OSM externo al límite candidato; probable piscina residencial privada."
                alerta = "Piscina aledaña fuera del recinto; verificar si es residencial privada (no UAGRM)"
            elif spatial_rel == "cercano":
                concil_estado = "verificar_pertenencia_aledana"
                concil_motivo = "Polígono OSM en zona aledaña (≤ 150 m); la cercanía no prueba pertenencia UAGRM."
                alerta = "Zona aledaña fuera del límite candidato; verificar pertenencia UAGRM"
            elif sede_code == "VALLECITO":
                concil_estado = "pendiente_vallecito"
                concil_motivo = "Candidato OSM en El Vallecito (sede diferida pendiente de verificación)."
                alerta = "Sede El Vallecito pendiente de verificación de campo"
            else:
                concil_estado = "pendiente_revision_osm"
                concil_motivo = "Candidato OSM pendiente de verificación institucional."
                alerta = None

        by_record_id[rec_id] = {
            "type": "Feature",
            "id": rec_id,
            "geometry": feat["geometry"],
            "properties": {
                "layer": "candidato_pendiente",
                "entity_type": (
                    "punto_interes"
                    if geom_type == "Point"
                    else "via"
                    if geom_type == "LineString"
                    else "area"
                ),
                "estado_verificacion": "pendiente",
                "es_nombre_oficial": False,
                "codigo": rec_id,
                "record_id": rec_id,
                "osm_id": valid_osm,
                "osm_url": (
                    f"https://www.openstreetmap.org/{valid_osm}"
                    if valid_osm
                    else None
                ),
                "osm_refs": [valid_osm] if valid_osm else [],
                "fuentes_relacionadas": fuentes_rel,
                "origen_datos": "osm",
                "origen_datos_nombre": "OpenStreetMap (Overpass API · ODbL)",
                "reconciliado_unico": reconciled_unique,
                "conciliacion_codigo": concil_code,
                "conciliacion_estado": concil_estado,
                "conciliacion_motivo": concil_motivo,
                "alerta_revision": alerta,
                "geom_type": geom_type,
                "nombre": display_name,
                "nombre_registrado": registered_name,
                "sede": sede_code,
                "sede_nombre": sede_nombre,
                "categoria": cat_code,
                "categoria_nombre": cat_label,
                "tipo": cat_code,
                "tipo_nombre": cat_label,
                "sports": sports,
                "sports_es": [SPORT_LABELS_ES.get(s, s) for s in sports],
                "color": LAYER_DEFAULT_COLORS["candidato_pendiente"],
                "leisure": leisure,
                "sport": sport_raw,
                "building": p.get("building"),
                "material": p.get("surface"),
                "superficie": p.get("surface"),
                "acceso": p.get("access"),
                "operator": p.get("operator"),
                "source": p.get("source") or "OpenStreetMap (Overpass API)",
                "source_file": p.get("source_file"),
                "area_m2_preliminar": area_prelim,
                "area_metodo": p.get("area_metodo") if area_prelim is not None else None,
                "spatial_rel": p.get("spatial_rel") or "nominal",
                "distance_m": p.get("distance_m"),
                "boundary_ref": boundary_ref,
                "procedencia": "OpenStreetMap (ODbL) — candidato espacial sin verificar (NO oficial)",
                "grupo_id": 18,
            },
        }
    return list(by_record_id.values()), discarded_count


def _load_candidate_boundaries(root: Path) -> list[dict]:
    canonical_bnd = _read_json(root / "canonical/canonical_boundaries.geojson")
    if canonical_bnd and isinstance(canonical_bnd.get("features"), list):
        out = []
        for feat in canonical_bnd["features"]:
            p = dict(feat.get("properties") or {})
            if "bbox" not in p and feat.get("geometry"):
                p["bbox"] = _feature_bbox(feat["geometry"])
            if "sede" not in p and p.get("codigo"):
                p["sede"] = p["codigo"]
            out.append({**feat, "properties": p})
        return out

    data = _read_json(root / "raw/boundaries/limites_universitarios_osm_raw.geojson")
    if not data or not isinstance(data.get("features"), list):
        return []

    out = []
    for idx, feat in enumerate(data["features"]):
        p = feat.get("properties", {})
        osm_id = feat.get("id") or p.get("@id") or f"boundary/{idx}"
        name = p.get("name") or p.get("nombre") or str(osm_id)
        sede_code = _infer_sede_code(name) or f"LIMITE-{idx + 1}"
        out.append(
            {
                "type": "Feature",
                "id": str(osm_id),
                "geometry": feat["geometry"],
                "properties": {
                    "layer": "limite_candidato",
                    "estado_verificacion": "candidato_no_oficial",
                    "es_nombre_oficial": False,
                    "codigo": sede_code,
                    "osm_id": str(osm_id),
                    "osm_url": f"https://www.openstreetmap.org/{osm_id}",
                    "geom_type": feat.get("geometry", {}).get("type"),
                    "nombre": name,
                    "nombre_registrado": name,
                    "sede": sede_code,
                    "sede_nombre": name,
                    "categoria": "LIMITE_CANDIDATO",
                    "categoria_nombre": "Límite universitario candidato (OSM)",
                    "tipo": "LIMITE_CANDIDATO",
                    "tipo_nombre": "Límite universitario candidato (OSM)",
                    "color": LAYER_DEFAULT_COLORS["limite_candidato"],
                    "bbox": _feature_bbox(feat["geometry"]),
                    "procedencia": "OpenStreetMap (ODbL) — límite candidato no oficial",
                },
            }
        )
    return out


def _ensure_some_gis_data_exists(root: Path):
    expected_any = (
        root / "canonical/canonical_origin_records.geojson",
        root / "canonical/canonical_facilities.geojson",
        root / "processed/transformed_confirmed.geojson",
        root / "processed/confirmed.geojson",
        root / "review/qgis_work/spatial_candidates_work.geojson",
        root / "processed/candidates.geojson",
        root / "raw/boundaries/limites_universitarios_osm_raw.geojson",
    )
    if not any(p.exists() for p in expected_any):
        unavailable(
            "GIS_FILES_MISSING",
            "No se encontraron archivos derivados GIS en el volumen local. Ejecuta validate.py, classify.py y spatial_select.py.",
        )


def local_list_layer(layer: str, filters: Filters) -> dict:
    root = _gis_root()
    _ensure_some_gis_data_exists(root)
    confirmed = _load_confirmed_by_layer(root)
    features = _filter_features(confirmed[layer], filters)
    return {
        "type": "FeatureCollection",
        "crs": "EPSG:4326",
        "layer": layer,
        "features": features,
    }


def local_get_area_by_code(codigo: str) -> dict:
    root = _gis_root()
    _ensure_some_gis_data_exists(root)
    confirmed = _load_confirmed_by_layer(root)["area"]
    for feat in confirmed:
        if feat["properties"]["codigo"] == codigo:
            return feat
    raise HTTPException(
        404,
        detail={
            "code": "NOT_FOUND",
            "message": "Instalación deportiva confirmada no encontrada.",
        },
    )


def local_list_sedes() -> dict:
    root = _gis_root()
    _ensure_some_gis_data_exists(root)
    boundaries = _load_candidate_boundaries(root)
    items = []
    for b in boundaries:
        p = b["properties"]
        items.append(
            {
                "codigo": p["codigo"],
                "nombre": p["nombre"],
                "tipo": "limite_candidato_osm",
                "osm_id": p["osm_id"],
                "estado": "candidato_no_oficial",
                "bbox": p["bbox"],
            }
        )
    return {"items": items}


def local_list_catalogos() -> dict:
    return {
        "tipo_area": [
            {"codigo": "CANCHA_FUTBOL", "nombre": "Cancha de fútbol", "categoria": "deportivo", "color": "#1A7F37"},
            {"codigo": "CANCHA_MULTIPLE", "nombre": "Cancha múltiple", "categoria": "deportivo", "color": "#1A7F37"},
            {"codigo": "PISTA_ATLETISMO", "nombre": "Pista de atletismo", "categoria": "deportivo", "color": "#1A7F37"},
            {"codigo": "PISCINA", "nombre": "Piscina", "categoria": "deportivo", "color": "#1A7F37"},
        ],
        "tipo_punto": [
            {"codigo": "ENTRADA", "nombre": "Entrada", "categoria": "acceso", "color": "#24292F"},
            {"codigo": "SANITARIO", "nombre": "Sanitario", "categoria": "servicios_basicos", "color": "#0969DA"},
        ],
        "tipo_via": [
            {"codigo": "SENDERO", "nombre": "Sendero peatonal", "categoria": "peatonal", "color": "#A0522D"},
        ],
    }


def local_list_leyenda() -> dict:
    return {
        "items": [
            {
                "capa": "area",
                "categoria": "Campos confirmados",
                "color": "#1A7F37",
                "tipos": [{"codigo": "DEPORTIVO", "nombre": "Instalaciones verificadas"}],
            },
            {
                "capa": "edificio",
                "categoria": "Edificios confirmados",
                "color": "#1D4ED8",
                "tipos": [{"codigo": "EDIFICIO_DEPORTIVO", "nombre": "Coliseos y gimnasios"}],
            },
            {
                "capa": "punto_interes",
                "categoria": "Accesos y puntos",
                "color": "#24292F",
                "tipos": [{"codigo": "ENTRADA", "nombre": "Entradas y servicios"}],
            },
            {
                "capa": "via",
                "categoria": "Senderos y vías",
                "color": "#A0522D",
                "tipos": [{"codigo": "SENDERO", "nombre": "Senderos peatonales"}],
            },
            {
                "capa": "candidato_pendiente",
                "categoria": "Candidatos OSM pendientes (local)",
                "color": "#D97706",
                "tipos": [{"codigo": "PENDIENTE_OSM", "nombre": "OpenStreetMap sin verificar"}],
            },
            {
                "capa": "candidato_pendiente",
                "categoria": "Digitalización manual pendiente",
                "color": "#C2410C",
                "tipos": [{"codigo": "PENDIENTE_DIG", "nombre": "Google Earth Pro (pendiente evidencia)"}],
            },
            {
                "capa": "limite_candidato",
                "categoria": "Límites candidatos (OSM)",
                "color": "#6D28D9",
                "tipos": [{"codigo": "LIMITE_OSM", "nombre": "Referencia no oficial"}],
            },
        ]
    }


def local_get_map_geojson(filters: Filters) -> dict:
    root = _gis_root()
    _ensure_some_gis_data_exists(root)
    review_entries = _load_review_entries(root)
    confirmed = _load_confirmed_by_layer(root)
    candidates, discarded_from_candidates = _load_pending_candidates(root, review_entries)
    boundaries = _load_candidate_boundaries(root)
    discarded_total = max(
        discarded_from_candidates,
        sum(
            1
            for entry in review_entries.values()
            if str(entry.get("status", "pendiente")) == "descartado"
        ),
    )

    filtered_areas = _filter_features(confirmed["area"], filters)
    filtered_edificios = _filter_features(confirmed["edificio"], filters)
    filtered_puntos = _filter_features(confirmed["punto_interes"], filters)
    filtered_vias = _filter_features(confirmed["via"], filters)
    filtered_candidates = _filter_features(candidates, filters)
    filtered_boundaries = (
        [b for b in boundaries if b["properties"].get("sede") == filters.sede]
        if filters.sede
        else boundaries
    )

    confirmed_total = (
        len(filtered_areas)
        + len(filtered_edificios)
        + len(filtered_puntos)
        + len(filtered_vias)
    )
    osm_count = sum(
        1 for c in filtered_candidates if c["properties"].get("origen_datos") == "osm"
    )
    manual_count = sum(
        1
        for c in filtered_candidates
        if c["properties"].get("origen_datos") == "digitalizacion_manual"
    )
    reconciled_unique_count = confirmed_total + sum(
        1
        for c in filtered_candidates
        if c["properties"].get("reconciliado_unico") is not False
    )

    return {
        "crs": "EPSG:4326",
        "mode": "local_geojson",
        "data_source": "geojson",
        "warning": (
            "Los límites universitarios, candidatos OSM (ODbL) y digitalizaciones manuales "
            "son datos de trabajo pendientes de verificación institucional."
        ),
        "counts": {
            "confirmed": confirmed_total,
            "pending_candidates": len(filtered_candidates),
            "osm_candidates": osm_count,
            "manual_digitized": manual_count,
            "reconciled_unique": reconciled_unique_count,
            "discarded_excluded": discarded_total,
            "boundaries": len(filtered_boundaries),
        },
        "layers": {
            "areas": {"type": "FeatureCollection", "crs": "EPSG:4326", "layer": "area", "features": filtered_areas},
            "edificios": {"type": "FeatureCollection", "crs": "EPSG:4326", "layer": "edificio", "features": filtered_edificios},
            "puntos_interes": {"type": "FeatureCollection", "crs": "EPSG:4326", "layer": "punto_interes", "features": filtered_puntos},
            "vias": {"type": "FeatureCollection", "crs": "EPSG:4326", "layer": "via", "features": filtered_vias},
            "candidatos_pendientes": {
                "type": "FeatureCollection",
                "crs": "EPSG:4326",
                "layer": "candidato_pendiente",
                "features": filtered_candidates,
            },
            "limites_candidatos": {
                "type": "FeatureCollection",
                "crs": "EPSG:4326",
                "layer": "limite_candidato",
                "features": filtered_boundaries,
            },
        },
        "sedes": local_list_sedes()["items"],
        "leyenda": local_list_leyenda()["items"],
    }

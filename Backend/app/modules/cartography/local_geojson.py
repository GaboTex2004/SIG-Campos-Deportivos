"""Modo de trabajo local de solo lectura sobre archivos GeoJSON derivados del módulo GIS.

Nunca se habilita en producción (protegido por use_local_geojson()).
Diferencia estrictamente instalaciones confirmadas, candidatos pendientes y descartados.
"""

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

SEDE_CODE_HINTS = (
    ("campus universitario", "CAMPUS"),
    ("ciudadela universitaria", "CU"),
    ("ciudad universitaria", "CU"),
    ("vallecito", "VALLECITO"),
    ("museo", "MUSEO"),
)

SEDE_SYNONYMS = {
    "CU": ("cu", "ciudad universitaria", "ciudadela universitaria"),
    "CAMPUS": ("campus", "campus universitario"),
    "VALLECITO": ("vallecito", "el vallecito"),
    "MUSEO": ("museo",),
}

SPORT_LABELS_ES = {
    "soccer": "fútbol",
    "basketball": "básquet",
    "volleyball": "voleibol",
    "multi": "multideportivo",
    "tennis": "tenis",
    "padel": "pádel",
    "running": "atletismo",
    "fitness": "ejercicio",
    "racquet": "raquetbol",
}

CATEGORY_BY_LEISURE = {
    "pitch": ("CANCHA", "Cancha deportiva"),
    "swimming_pool": ("PISCINA", "Piscina"),
    "stadium": ("ESTADIO", "Estadio"),
    "sports_centre": ("CENTRO_DEPORTIVO", "Centro deportivo"),
    "track": ("PISTA", "Pista deportiva"),
    "fitness_station": ("ESTACION_FITNESS", "Estación de ejercicio"),
}

SEARCH_SYNONYMS = {
    "soccer": ("futbol", "soccer"),
    "basketball": ("basquet", "basquetbol", "baloncesto", "basketball"),
    "swimming_pool": ("piscina", "natacion", "swimming_pool", "swimming"),
    "volleyball": ("voleibol", "voley", "volleyball"),
    "multi": ("multi", "multideportivo", "polifuncional", "cancha multiple"),
    "stadium": ("estadio", "stadium"),
    "tennis": ("tenis", "tennis"),
    "running": ("atletismo", "pista de atletismo", "running", "track"),
    "fitness": ("ejercicio", "entrenamiento", "fitness"),
}

LAYER_DEFAULT_COLORS = {
    "area": "#1A7F37",
    "edificio": "#1D4ED8",
    "punto_interes": "#24292F",
    "via": "#A0522D",
    "candidato_pendiente": "#D97706",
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
        props.get("osm_id") or "",
        props.get("tipo") or "",
        props.get("tipo_nombre") or "",
        props.get("categoria") or "",
        props.get("categoria_nombre") or "",
        props.get("sede") or "",
        props.get("sede_nombre") or "",
        props.get("boundary_ref") or "",
        props.get("sport") or "",
        props.get("leisure") or "",
        props.get("operator") or "",
        props.get("material") or "",
        " ".join(props.get("alias") or []),
    ]
    sede = props.get("sede")
    if sede in SEDE_SYNONYMS:
        parts.extend(SEDE_SYNONYMS[sede])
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
    out = []
    for f in features:
        p = f.get("properties", {})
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


def _load_review_statuses(root: Path) -> dict[str, str]:
    manifest = _read_json(root / "review/review_manifest.json")
    if not isinstance(manifest, dict):
        return {}
    reviews = manifest.get("reviews", {})
    if not isinstance(reviews, dict):
        return {}
    return {k: str(v.get("status", "pendiente")) for k, v in reviews.items() if isinstance(v, dict)}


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
        codigo = norm.get("codigo") or rev.get("codigo") or props.get("@id") or feat.get("id")
        osm_id = rev.get("osm_origin") or props.get("@id")
        tipo_code = norm.get("tipo_propuesto") or rev.get("tipo") or (
            "EDIFICIO_DEPORTIVO" if layer == "edificio" else None
        )
        grouped[layer].append(
            {
                "type": "Feature",
                "id": str(codigo),
                "geometry": feat["geometry"],
                "properties": {
                    "layer": layer,
                    "estado_verificacion": "confirmado",
                    "es_nombre_oficial": True,
                    "codigo": str(codigo),
                    "osm_id": osm_id,
                    "osm_url": (
                        f"https://www.openstreetmap.org/{osm_id}"
                        if isinstance(osm_id, str) and re.fullmatch(r"(node|way|relation)/[0-9]+", osm_id)
                        else None
                    ),
                    "geom_type": feat["geometry"]["type"],
                    "nombre": norm.get("nombre") or rev.get("nombre") or props.get("name"),
                    "nombre_registrado": norm.get("nombre") or rev.get("nombre") or props.get("name"),
                    "sede": norm.get("sede") or rev.get("sede"),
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
                        if rev.get("source_type") == "manual_survey"
                        else "OpenStreetMap (ODbL) + verificación Grupo 18"
                    ),
                    "grupo_id": norm.get("grupo_id", 18),
                },
            }
        )
    return grouped


def _load_pending_candidates(root: Path, review_statuses: dict[str, str]) -> tuple[list[dict], int]:
    spatial = _read_json(root / "review/qgis_work/spatial_candidates_work.geojson")
    nominal = _read_json(root / "processed/candidates.geojson")
    if spatial is None and nominal is None:
        return [], 0

    by_osm_id: dict[str, dict] = {}
    discarded_count = 0

    source_list = (spatial.get("features", []) if spatial else []) + (
        nominal.get("features", []) if nominal else []
    )

    for feat in source_list:
        p = feat.get("properties", {})
        osm_id = p.get("osm_id") or p.get("@id") or feat.get("id")
        if not osm_id or osm_id in by_osm_id:
            continue
        status = (
            review_statuses.get(osm_id)
            or p.get("review_status")
            or p.get("_review", {}).get("status", "pendiente")
        )
        if status == "descartado":
            discarded_count += 1
            continue
        if status == "confirmado":
            continue

        boundary_ref = p.get("boundary_ref")
        sede_code = _infer_sede_code(boundary_ref)
        leisure = p.get("leisure")
        review_sports = p.get("_review", {}).get("sports")
        sports = (
            [str(s).strip().lower() for s in review_sports if str(s).strip()]
            if isinstance(review_sports, list) and review_sports
            else _parse_sports(p.get("sport"))
        )
        sport_raw = ";".join(sports) if sports else p.get("sport")
        cat_code, cat_label = CATEGORY_BY_LEISURE.get(
            leisure or "", ("OTRO_DEPORTIVO", "Instalación deportiva")
        )
        registered_name = p.get("name") or None
        display_name = _candidate_descriptive_label(leisure, sports, registered_name)
        geom_type = feat.get("geometry", {}).get("type")
        area_prelim = p.get("area_m2_preliminar")
        # Strictly null for points/lines — never 0 m²
        if geom_type not in {"Polygon", "MultiPolygon"}:
            area_prelim = None

        by_osm_id[osm_id] = {
            "type": "Feature",
            "id": str(osm_id),
            "geometry": feat["geometry"],
            "properties": {
                "layer": "candidato_pendiente",
                "estado_verificacion": "pendiente",
                "es_nombre_oficial": False,
                "codigo": str(osm_id),
                "osm_id": str(osm_id),
                "osm_url": p.get("osm_url") or f"https://www.openstreetmap.org/{osm_id}",
                "geom_type": geom_type,
                "nombre": display_name,
                "nombre_registrado": registered_name,
                "sede": sede_code,
                "sede_nombre": boundary_ref,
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
                "acceso": p.get("access"),
                "operator": p.get("operator"),
                "source": p.get("source"),
                "source_file": p.get("source_file"),
                "area_m2_preliminar": area_prelim,
                "area_metodo": p.get("area_metodo") if area_prelim is not None else None,
                "spatial_rel": p.get("spatial_rel") or "nominal",
                "distance_m": p.get("distance_m"),
                "boundary_ref": boundary_ref,
                "procedencia": "OpenStreetMap (ODbL) — candidato sin verificar (NO oficial)",
                "grupo_id": 18,
            },
        }
    return list(by_osm_id.values()), discarded_count


def _load_candidate_boundaries(root: Path) -> list[dict]:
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
                "categoria": "Candidatos pendientes (local)",
                "color": "#D97706",
                "tipos": [{"codigo": "PENDIENTE", "nombre": "Requiere verificación UAGRM"}],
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
    review_statuses = _load_review_statuses(root)
    confirmed = _load_confirmed_by_layer(root)
    candidates, discarded_from_candidates = _load_pending_candidates(root, review_statuses)
    boundaries = _load_candidate_boundaries(root)
    discarded_total = max(
        discarded_from_candidates,
        sum(1 for st in review_statuses.values() if st == "descartado"),
    )

    filtered_areas = _filter_features(confirmed["area"], filters)
    filtered_edificios = _filter_features(confirmed["edificio"], filters)
    filtered_puntos = _filter_features(confirmed["punto_interes"], filters)
    filtered_vias = _filter_features(confirmed["via"], filters)
    filtered_candidates = _filter_features(candidates, filters)

    confirmed_total = (
        len(filtered_areas)
        + len(filtered_edificios)
        + len(filtered_puntos)
        + len(filtered_vias)
    )

    return {
        "crs": "EPSG:4326",
        "mode": "local_geojson",
        "data_source": "geojson",
        "warning": (
            "MODO DE TRABAJO LOCAL (GeoJSON) — Los límites universitarios y candidatos deportivos "
            "pendientes son datos de trabajo OSM sin verificación institucional definitiva."
        ),
        "counts": {
            "confirmed": confirmed_total,
            "pending_candidates": len(filtered_candidates),
            "discarded_excluded": discarded_total,
            "boundaries": len(boundaries),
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
                "features": boundaries,
            },
        },
        "sedes": local_list_sedes()["items"],
        "leyenda": local_list_leyenda()["items"],
    }

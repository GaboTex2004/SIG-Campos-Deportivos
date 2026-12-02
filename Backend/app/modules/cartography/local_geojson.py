"""Modo de trabajo local de solo lectura sobre archivos GeoJSON derivados del módulo GIS.

Nunca se habilita en producción (protegido por use_local_geojson()).
Diferencia estrictamente instalaciones confirmadas, candidatos pendientes y descartados.
"""

import json
import unicodedata
from pathlib import Path
from fastapi import HTTPException
from app.core.config import settings
from app.core.errors import unavailable
from app.modules.infrastructure.schemas import Filters, parse_bbox

SEDE_CODE_HINTS = (
    ("campus universitario", "CAMPUS"),
    ("ciudadela universitaria", "CU"),
    ("ciudad universitaria", "CU"),
    ("vallecito", "VALLECITO"),
    ("museo", "MUSEO"),
)

LAYER_DEFAULT_COLORS = {
    "area": "#1A7F37",
    "edificio": "#1D4ED8",
    "punto_interes": "#24292F",
    "via": "#A0522D",
    "candidato_pendiente": "#D97706",
    "limite_candidato": "#6D28D9",
}


def _norm(value: str) -> str:
    return (
        unicodedata.normalize("NFD", value or "")
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
        .strip()
    )


def _infer_sede_code(name: str | None) -> str | None:
    if not name:
        return None
    low = _norm(name)
    for hint, code in SEDE_CODE_HINTS:
        if hint in low:
            return code
    return None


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


def _filter_features(features: list[dict], filters: Filters) -> list[dict]:
    bbox_tuple = parse_bbox(filters.bbox)
    query = _norm(filters.q)
    out = []
    for f in features:
        p = f.get("properties", {})
        if filters.sede and (p.get("sede") or "") != filters.sede:
            continue
        if filters.tipo and (p.get("tipo") or "") != filters.tipo:
            continue
        if query:
            haystack = _norm(
                " ".join(
                    str(v)
                    for v in (
                        p.get("nombre") or "",
                        p.get("codigo") or "",
                        p.get("osm_id") or "",
                        p.get("tipo") or "",
                        p.get("tipo_nombre") or "",
                        p.get("sede") or "",
                        p.get("sede_nombre") or "",
                        p.get("boundary_ref") or "",
                        p.get("sport") or "",
                        p.get("leisure") or "",
                    )
                )
            )
            if query not in haystack:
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
        grouped[layer].append(
            {
                "type": "Feature",
                "id": str(codigo),
                "geometry": feat["geometry"],
                "properties": {
                    "layer": layer,
                    "estado_verificacion": "confirmado",
                    "codigo": str(codigo),
                    "osm_id": rev.get("osm_origin") or props.get("@id"),
                    "nombre": norm.get("nombre") or rev.get("nombre") or props.get("name"),
                    "sede": norm.get("sede") or rev.get("sede"),
                    "tipo": norm.get("tipo_propuesto") or rev.get("tipo") or ("EDIFICIO_DEPORTIVO" if layer == "edificio" else None),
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
        status = review_statuses.get(osm_id) or p.get("review_status") or p.get("_review", {}).get("status", "pendiente")
        if status == "descartado":
            discarded_count += 1
            continue
        if status == "confirmado":
            continue

        boundary_ref = p.get("boundary_ref")
        sede_code = _infer_sede_code(boundary_ref)
        sport = p.get("sport")
        leisure = p.get("leisure")
        tipo_label = sport or leisure or "CANDIDATO_OSM"
        nombre = p.get("name") or f"Candidato OSM ({leisure or 'deportivo'})"

        by_osm_id[osm_id] = {
            "type": "Feature",
            "id": str(osm_id),
            "geometry": feat["geometry"],
            "properties": {
                "layer": "candidato_pendiente",
                "estado_verificacion": "pendiente",
                "codigo": str(osm_id),
                "osm_id": str(osm_id),
                "nombre": nombre,
                "sede": sede_code,
                "sede_nombre": boundary_ref,
                "tipo": str(tipo_label).upper().replace(";", "_"),
                "tipo_nombre": f"{leisure or 'deportivo'}{f' ({sport})' if sport else ''}",
                "color": LAYER_DEFAULT_COLORS["candidato_pendiente"],
                "leisure": leisure,
                "sport": sport,
                "material": p.get("surface"),
                "acceso": p.get("access"),
                "operator": p.get("operator"),
                "source": p.get("source"),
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
                    "codigo": sede_code,
                    "osm_id": str(osm_id),
                    "nombre": name,
                    "sede": sede_code,
                    "sede_nombre": name,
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
    seen = set()
    for b in boundaries:
        p = b["properties"]
        code = p["codigo"]
        seen.add(code)
        items.append(
            {
                "codigo": code,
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

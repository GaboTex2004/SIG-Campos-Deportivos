import argparse
import json
from copy import deepcopy
from pathlib import Path

from common import (
    DEFAULT_METRIC_EPSG,
    EXPECTED_GEOM_TYPES,
    OSM_ID_RE,
    PROCESSED_DIR,
    REJECTED_DIR,
    ROOT,
    collection,
    issues,
    preliminary_area_m2,
    read,
    write,
)


def _geodesic_area_m2(geom_dict) -> float:
    from pyproj import Geod
    from shapely.geometry import shape

    geod = Geod(ellps="WGS84")
    geom = shape(geom_dict)
    area, _ = geod.geometry_area_perimeter(geom)
    return round(abs(area), 2)


def _geodesic_length_m(geom_dict) -> float:
    """Longitud geodésica en metros para una LineString (nunca para puntos)."""
    from pyproj import Geod
    from shapely.geometry import shape

    geod = Geod(ellps="WGS84")
    geom = shape(geom_dict)
    if geom.geom_type != "LineString":
        raise ValueError("La longitud solo se calcula sobre LineString")
    return round(abs(geod.geometry_length(geom)), 2)


def _propose_area_type(tags: dict):
    sport = tags.get("sport")
    leisure = tags.get("leisure")
    if leisure == "swimming_pool":
        return "PISCINA"
    if leisure == "track":
        return "PISTA_ATLETISMO"
    if sport == "soccer":
        return "CANCHA_FUTBOL"
    if sport and (";" in sport or sport == "multi"):
        return "CANCHA_MULTIPLE"
    return None


def _propose_material(surface: str | None):
    return {
        "grass": "cesped_natural",
        "artificial_turf": "cesped_sintetico",
        "concrete": "cemento",
        "asphalt": "pavimento",
        "dirt": "tierra",
        "gravel": "ripio",
    }.get(surface)


def transform(feature):
    errors = issues(feature, allow_survey_id=True)
    if errors:
        raise ValueError("; ".join(errors))

    f = deepcopy(feature)
    changes = []
    geom_type = f["geometry"]["type"]

    tags = f["properties"]
    review = tags.get("_review", {})
    status = review.get("status", "pendiente")
    entity_type = review.get("entity_type")
    if not entity_type:
        if geom_type == "Point":
            entity_type = "punto_interes"
        elif geom_type == "LineString":
            entity_type = "via"
        else:
            entity_type = "area"

    # Solo las capas poligonales promueven Polygon -> MultiPolygon. Un punto o
    # una línea jamás se convierten en polígono con buffers o anchos inventados.
    if geom_type == "Polygon" and entity_type in {"area", "edificio"}:
        f["geometry"] = {
            "type": "MultiPolygon",
            "coordinates": [f["geometry"]["coordinates"]],
        }
        changes.append("Polygon -> MultiPolygon; anillos preservados")
        geom_type = "MultiPolygon"

    allowed = EXPECTED_GEOM_TYPES.get(entity_type, set())
    if geom_type not in allowed:
        raise ValueError(
            f"Entidad {entity_type} requiere geometría {sorted(allowed)} "
            f"(recibido: {geom_type}); no se inventan buffers ni anchos"
        )

    area_prelim = preliminary_area_m2(f["geometry"], DEFAULT_METRIC_EPSG)
    area_m2 = None
    longitud_m = None
    if status == "confirmado":
        if entity_type in {"area", "edificio"}:
            area_m2 = _geodesic_area_m2(f["geometry"])
            changes.append("area_m2 calculada con WGS84 Geod")
        elif entity_type == "via":
            longitud_m = _geodesic_length_m(f["geometry"])
            changes.append("longitud_m calculada con WGS84 Geod")

    tipo_propuesto = review.get("tipo") or (
        _propose_area_type(tags) if entity_type == "area" else None
    )
    material = review.get("material") or _propose_material(tags.get("surface"))
    sports = review.get("sports")
    if not isinstance(sports, list):
        raw_sport = tags.get("sport")
        sports = [s.strip().lower() for s in str(raw_sport).split(";") if s.strip()] if raw_sport else []

    raw_osm_origin = review.get("osm_origin") or tags.get("@id")
    valid_osm_origin = (
        str(raw_osm_origin)
        if isinstance(raw_osm_origin, str) and OSM_ID_RE.fullmatch(raw_osm_origin)
        else None
    )

    tags["_normalized"] = {
        "entity_type": entity_type,
        "nombre": review.get("nombre") or tags.get("name"),
        "tipo_propuesto": tipo_propuesto,
        "material": material,
        "codigo": review.get("codigo"),
        "sede": review.get("sede"),
        "acceso": review.get("acceso"),
        "uso": review.get("uso") or ("deportivo" if entity_type == "edificio" else None),
        "pisos": review.get("pisos"),
        "ascensor": review.get("ascensor"),
        "accesible": review.get("accesible"),
        "techado": review.get("techado"),
        "nota": review.get("notes"),
        "grupo_id": 18,
        "area_m2": area_m2,
        "area_m2_preliminar": area_prelim,
        "area_metodo_preliminar": f"EPSG:{DEFAULT_METRIC_EPSG}" if area_prelim is not None else None,
        "longitud_m": longitud_m,
        "sports": sports,
        "crs": "EPSG:4326",
        "osm_origin": valid_osm_origin,
        "source_type": review.get("source_type", "osm"),
        "transformations": changes,
    }
    return f


def transform_collection(data):
    if data.get("crs"):
        raise ValueError("CRS explícito requiere revisión; no se reasigna silenciosamente")
    ok = []
    bad = []
    for f in data["features"]:
        try:
            ok.append(transform(f))
        except ValueError as e:
            rejected = deepcopy(f)
            rejected["properties"]["_error"] = str(e)
            bad.append(rejected)
    return collection(ok, data), collection(bad, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", type=Path, default=PROCESSED_DIR / "classified.geojson"
    )
    parser.add_argument(
        "--confirmed-input", type=Path, default=PROCESSED_DIR / "confirmed.geojson"
    )
    args = parser.parse_args()

    classified_data = read(args.input)
    try:
        ok_fc, bad_fc = transform_collection(classified_data)
    except ValueError as e:
        raise SystemExit(str(e))
    write(PROCESSED_DIR / "transformed_pending.geojson", ok_fc)
    write(REJECTED_DIR / "transform_rejected.geojson", bad_fc)

    confirmed_count = 0
    if args.confirmed_input.exists():
        conf_data = read(args.confirmed_input)
        conf_ok, conf_bad = transform_collection(conf_data)
        write(PROCESSED_DIR / "transformed_confirmed.geojson", conf_ok)
        confirmed_count = len(conf_ok["features"])
        if conf_bad["features"]:
            write(REJECTED_DIR / "transform_confirmed_rejected.geojson", conf_bad)

    print(
        json.dumps(
            {
                "transformed_pending": len(ok_fc["features"]),
                "transformed_confirmed": confirmed_count,
                "rejected": len(bad_fc["features"]),
                "published": 0,
            },
            ensure_ascii=False,
        )
    )

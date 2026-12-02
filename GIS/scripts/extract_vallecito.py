"""Extracción puntual de elementos deportivos OSM para el entorno de UAGRM El Vallecito (way/352339564).

BBox preliminar (EPSG:4326): sur=-17.703, oeste=-63.152, norte=-17.692, este=-63.138.
No sobrescribe GIS/data/raw/campos_deportivos_osm_raw.geojson.
"""

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from common import ROOT, digest, write

VALLECITO_DIR = ROOT / "data/raw/vallecito"
VALLECITO_GEOJSON = VALLECITO_DIR / "campos_deportivos_vallecito_raw.geojson"
VALLECITO_META = VALLECITO_DIR / "extraction_metadata.json"
VALLECITO_QUERY_FILE = VALLECITO_DIR / "overpass_query.overpassql"

BBOX = (-17.703, -63.152, -17.692, -63.138)  # (south, west, north, east)

OVERPASS_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)


def build_overpass_query(bbox=BBOX) -> str:
    s, w, n, e = bbox
    bb = f"{s},{w},{n},{e}"
    return (
        "[out:json][timeout:25];\n"
        "(\n"
        f'  nwr["leisure"="pitch"]({bb});\n'
        f'  nwr["leisure"="sports_centre"]({bb});\n'
        f'  nwr["leisure"="stadium"]({bb});\n'
        f'  nwr["leisure"="track"]({bb});\n'
        f'  nwr["leisure"="swimming_pool"]({bb});\n'
        f'  nwr["leisure"="fitness_station"]({bb});\n'
        f'  nwr["building"="sports_hall"]({bb});\n'
        ");\n"
        "out geom;\n"
    )


def _element_to_feature(el: dict):
    el_type = el.get("type")
    el_id = el.get("id")
    tags = dict(el.get("tags") or {})
    if not tags:
        return None
    osm_id = f"{el_type}/{el_id}"
    props = {"@id": osm_id, **tags}

    if el_type == "node" and "lon" in el and "lat" in el:
        geom = {"type": "Point", "coordinates": [el["lon"], el["lat"]]}
    elif el_type == "way" and el.get("geometry"):
        coords = [[pt["lon"], pt["lat"]] for pt in el["geometry"]]
        if len(coords) >= 4 and coords[0] == coords[-1]:
            geom = {"type": "Polygon", "coordinates": [coords]}
        elif len(coords) >= 2:
            geom = {"type": "LineString", "coordinates": coords}
        else:
            return None
    elif el_type == "relation" and el.get("members"):
        outers = []
        inners = []
        for m in el["members"]:
            if m.get("type") == "way" and m.get("geometry"):
                ring = [[pt["lon"], pt["lat"]] for pt in m["geometry"]]
                if len(ring) >= 4 and ring[0] == ring[-1]:
                    if m.get("role") == "inner":
                        inners.append(ring)
                    else:
                        outers.append(ring)
        if len(outers) == 1:
            geom = {"type": "Polygon", "coordinates": [outers[0], *inners]}
        elif len(outers) > 1:
            geom = {"type": "MultiPolygon", "coordinates": [[o] for o in outers]}
        else:
            return None
    else:
        return None

    return {
        "type": "Feature",
        "id": osm_id,
        "properties": props,
        "geometry": geom,
    }


def overpass_json_to_geojson(payload: dict, timestamp_iso: str) -> dict:
    features = []
    seen = set()
    for el in payload.get("elements", []):
        feat = _element_to_feature(el)
        if not feat:
            continue
        fid = feat["properties"]["@id"]
        if fid in seen:
            continue
        seen.add(fid)
        features.append(feat)
    return {
        "type": "FeatureCollection",
        "generator": "sig-deportivo-uagrm/extract_vallecito.py (Overpass API)",
        "copyright": "The data included in this document is from www.openstreetmap.org. The data is made available under ODbL.",
        "timestamp": timestamp_iso,
        "features": features,
    }


def run_extraction(
    output_geojson: Path = VALLECITO_GEOJSON,
    meta_path: Path = VALLECITO_META,
    query_path: Path = VALLECITO_QUERY_FILE,
    timeout: int = 30,
):
    query = build_overpass_query()
    query_path.parent.mkdir(parents=True, exist_ok=True)
    query_path.write_text(query, encoding="utf-8")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    last_error = None
    used_endpoint = None
    payload = None

    for endpoint in OVERPASS_ENDPOINTS:
        req = urllib.request.Request(
            endpoint,
            data=urllib.parse.urlencode({"data": query}).encode("utf-8"),
            headers={
                "User-Agent": "SIG-Deportivo-UAGRM-Grupo18/1.0 (Academic GIS Project INF442-SA)",
                "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                used_endpoint = endpoint
                break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_error = f"{endpoint}: {exc}"

    if payload is None:
        meta = {
            "status": "extraction_failed_manual_required",
            "extracted_at_utc": now_iso,
            "target_boundary": "way/352339564 (UAGRM El Vallecito)",
            "bbox_epsg4326": {"south": BBOX[0], "west": BBOX[1], "north": BBOX[2], "east": BBOX[3]},
            "query_file": str(query_path.relative_to(ROOT).as_posix()),
            "error": last_error,
            "note": (
                "No se pudo completar la consulta automática a Overpass. Ejecuta manualmente "
                "overpass_query.overpassql en overpass-turbo.eu y guarda el GeoJSON en "
                "GIS/data/raw/vallecito/campos_deportivos_vallecito_raw.geojson."
            ),
        }
        write(meta_path, meta)
        return meta

    geojson_data = overpass_json_to_geojson(payload, now_iso)
    write(output_geojson, geojson_data)
    count = len(geojson_data["features"])
    meta = {
        "status": "completed",
        "extracted_at_utc": now_iso,
        "endpoint": used_endpoint,
        "target_boundary": "way/352339564 (UAGRM El Vallecito)",
        "bbox_epsg4326": {"south": BBOX[0], "west": BBOX[1], "north": BBOX[2], "east": BBOX[3]},
        "query_file": str(query_path.relative_to(ROOT).as_posix()),
        "output_file": str(output_geojson.relative_to(ROOT).as_posix()),
        "sha256": digest(output_geojson),
        "features_extracted": count,
        "osm_timestamp": payload.get("osm3s", {}).get("timestamp_osm_base"),
        "copyright": geojson_data["copyright"],
        "note": (
            "No se encontraron elementos deportivos registrados en OpenStreetMap dentro de la extracción; "
            "esto NO demuestra ausencia de infraestructura deportiva real en El Vallecito (requiere levantamiento de campo)."
            if count == 0
            else "Elementos deportivos extraídos de OpenStreetMap como candidatos pendientes de verificación; no confirmados como UAGRM."
        ),
    }
    write(meta_path, meta)
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extracción Overpass para entorno de UAGRM El Vallecito.")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    result = run_extraction(timeout=args.timeout)
    print(json.dumps(result, ensure_ascii=False, indent=2))

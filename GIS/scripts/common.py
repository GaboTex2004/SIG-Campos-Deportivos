import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/campos_deportivos_osm_raw.geojson"
BOUNDARIES_RAW = ROOT / "data/raw/boundaries/limites_universitarios_osm_raw.geojson"
PROCESSED_DIR = ROOT / "data/processed"
REJECTED_DIR = ROOT / "data/rejected"
REVIEW_DIR = ROOT / "data/review"
REVIEW_MANIFEST = REVIEW_DIR / "review_manifest.json"
DIGITIZED_DIR = REVIEW_DIR / "digitized"
QGIS_WORK_DIR = REVIEW_DIR / "qgis_work"

OSM_ID_RE = re.compile(r"^(node|way|relation)/[0-9]+$")
SURVEY_ID_RE = re.compile(r"^survey/[A-Za-z0-9_-]+$")
CODE_RE = re.compile(r"^[A-Z0-9-]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

VALID_STATUSES = {"pendiente", "confirmado", "descartado"}
VALID_ENTITY_TYPES = {"area", "edificio", "punto_interes", "via"}
EXPECTED_GEOM_TYPES = {
    "area": {"MultiPolygon", "Polygon"},
    "edificio": {"MultiPolygon", "Polygon"},
    "punto_interes": {"Point"},
    "via": {"LineString"},
}

ACCEPTED_EPSG4326_CRS = {
    "EPSG:4326",
    "urn:ogc:def:crs:OGC:1.3:CRS84",
    "urn:ogc:def:crs:EPSG::4326",
    "OGC:CRS84",
    "CRS84",
}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def collection(features, source):
    return {
        "type": "FeatureCollection",
        "copyright": source.get("copyright", "OpenStreetMap contributors, ODbL"),
        "timestamp": source.get("timestamp"),
        "features": features,
    }


def positions(coords):
    if not isinstance(coords, (list, tuple)) or not coords:
        raise ValueError("Coordenadas vacías")
    if isinstance(coords[0], (int, float)):
        yield coords
    else:
        for item in coords:
            yield from positions(item)


def validate_crs_epsg4326(data: dict):
    """RFC 7946 GeoJSON defaults to WGS84 (EPSG:4326). Reject any explicit non-WGS84 CRS."""
    crs = data.get("crs")
    if crs is None:
        return "EPSG:4326"
    if isinstance(crs, str):
        if crs.strip() in ACCEPTED_EPSG4326_CRS:
            return "EPSG:4326"
        raise ValueError(f"CRS no compatible con EPSG:4326: {crs}")
    if isinstance(crs, dict):
        name = crs.get("properties", {}).get("name", "")
        if isinstance(name, str) and name.strip() in ACCEPTED_EPSG4326_CRS:
            return "EPSG:4326"
        raise ValueError(f"CRS explícito incompatible con EPSG:4326: {name or crs}")
    raise ValueError("Propiedad crs inválida; se requiere EPSG:4326")


def valid_record_id(record_id: str, allow_survey_id: bool = False) -> bool:
    if not isinstance(record_id, str):
        return False
    if OSM_ID_RE.fullmatch(record_id):
        return True
    if allow_survey_id and SURVEY_ID_RE.fullmatch(record_id):
        return True
    return False


def validate_geometry_dict(geom: dict, allowed_types=None):
    from shapely.geometry import shape
    from shapely.validation import explain_validity

    errors = []
    allowed = allowed_types or {"Point", "LineString", "Polygon", "MultiPolygon"}
    try:
        if not isinstance(geom, dict) or geom.get("type") not in allowed:
            raise ValueError(f"Tipo geométrico no soportado: {geom.get('type') if isinstance(geom, dict) else type(geom).__name__}")
        for p in positions(geom["coordinates"]):
            if (
                len(p) < 2
                or not all(
                    isinstance(v, (int, float))
                    and not isinstance(v, bool)
                    and math.isfinite(v)
                    for v in p
                )
                or not (-180 <= p[0] <= 180 and -90 <= p[1] <= 90)
            ):
                errors.append("Coordenada fuera de rango WGS84 (EPSG:4326)")
                break
        rings = (
            geom["coordinates"]
            if geom["type"] == "Polygon"
            else [r for poly in geom["coordinates"] for r in poly]
            if geom["type"] == "MultiPolygon"
            else []
        )
        if any(len(r) < 4 or r[0] != r[-1] for r in rings):
            errors.append("Anillo sin cierre o demasiado corto")
        g = shape(geom)
        if g.is_empty:
            errors.append("Geometría vacía")
        if not g.is_valid:
            errors.append(explain_validity(g))
    except (ValueError, KeyError, TypeError, IndexError) as e:
        errors.append(str(e))
    return errors


def issues(feature, allow_survey_id: bool = False):
    errors = []
    try:
        if feature.get("type") != "Feature" or not isinstance(
            feature.get("properties"), dict
        ):
            raise ValueError("Feature inválido")
        record_id = feature["properties"].get("@id")
        if not valid_record_id(record_id, allow_survey_id=allow_survey_id):
            errors.append("Identificador OSM/levantamiento ausente o inválido")
        if feature.get("id", record_id) != record_id:
            errors.append("id y @id no coinciden")
        errors.extend(validate_geometry_dict(feature["geometry"]))
    except (ValueError, KeyError, TypeError, IndexError) as e:
        errors.append(str(e))
    return errors


def load_review_manifest(path=REVIEW_MANIFEST):
    path = Path(path)
    if path.exists():
        data = read(path)
        if isinstance(data, dict) and isinstance(data.get("reviews"), dict):
            return data
        raise ValueError(f"Manifiesto de revisión inválido: {path}")
    return {
        "schema_version": 1,
        "description": (
            "Registro persistente de revisiones humanas del Grupo 18 (UAGRM). "
            "No se sobrescribe durante ejecuciones automáticas de classify.py."
        ),
        "source_sha256": digest(RAW) if RAW.exists() else None,
        "reviews": {},
    }


def save_review_manifest(manifest, path=REVIEW_MANIFEST):
    write(path, manifest)

import json, hashlib, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/campos_deportivos_osm_raw.geojson"
def read(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def write(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def collection(features, source):
    return {"type":"FeatureCollection", "copyright":source.get("copyright", "OpenStreetMap contributors, ODbL"), "timestamp":source.get("timestamp"), "features":features}
def positions(coords):
    if not isinstance(coords, (list, tuple)) or not coords: raise ValueError("Coordenadas vacías")
    if isinstance(coords[0], (int,float)):
        yield coords
    else:
        for item in coords: yield from positions(item)
def issues(feature):
    from shapely.geometry import shape
    from shapely.validation import explain_validity
    errors=[]
    try:
        if feature.get("type") != "Feature" or not isinstance(feature.get("properties"),dict): raise ValueError("Feature inválido")
        osm=feature["properties"].get("@id")
        if not isinstance(osm,str) or not re.fullmatch(r"(node|way|relation)/[0-9]+",osm): errors.append("Identificador OSM ausente o inválido")
        if feature.get("id",osm)!=osm: errors.append("id y @id no coinciden")
        geom=feature["geometry"]
        if geom["type"] not in {"Point","LineString","Polygon","MultiPolygon"}: raise ValueError("Tipo no soportado")
        for p in positions(geom["coordinates"]):
            if len(p)<2 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in p) or not(-180<=p[0]<=180 and -90<=p[1]<=90): errors.append("Coordenada fuera de rango");break
        rings=geom["coordinates"] if geom["type"]=="Polygon" else [r for poly in geom["coordinates"] for r in poly] if geom["type"]=="MultiPolygon" else []
        if any(len(r)<4 or r[0]!=r[-1] for r in rings): errors.append("Anillo sin cierre o demasiado corto")
        g=shape(geom)
        if g.is_empty: errors.append("Geometría vacía")
        if not g.is_valid: errors.append(explain_validity(g))
    except (ValueError,KeyError,TypeError,IndexError) as e: errors.append(str(e))
    return errors

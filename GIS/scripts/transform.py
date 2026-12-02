from copy import deepcopy
from common import *

def transform(feature):
    errors=issues(feature)
    if errors: raise ValueError("; ".join(errors))
    f=deepcopy(feature);changes=[]
    if f["geometry"]["type"]=="Polygon":
        f["geometry"]={"type":"MultiPolygon","coordinates":[f["geometry"]["coordinates"]]};changes.append("Polygon -> MultiPolygon; anillos preservados")
    tags=f["properties"];sport=tags.get("sport");leisure=tags.get("leisure")
    kind="PISCINA" if leisure=="swimming_pool" else "PISTA_ATLETISMO" if leisure=="track" else "CANCHA_FUTBOL" if sport=="soccer" else "CANCHA_MULTIPLE" if sport and (";" in sport or sport=="multi") else None
    tags["_normalized"]={"nombre":tags.get("name"),"tipo_propuesto":kind,"material":{"grass":"cesped_natural","artificial_turf":"cesped_sintetico","concrete":"cemento"}.get(tags.get("surface")),"codigo":None,"sede":None,"acceso":None,"grupo_id":18,"area_m2":None,"crs":"EPSG:4326","transformations":changes}
    return f

if __name__=="__main__":
    data=read(ROOT/"data/processed/classified.geojson");ok=[];bad=[]
    if data.get("crs"): raise SystemExit("CRS explícito requiere revisión; no se reasigna silenciosamente")
    for f in data["features"]:
        try: ok.append(transform(f))
        except ValueError as e:
            f["properties"]["_error"]=str(e);bad.append(f)
    write(ROOT/"data/processed/transformed_pending.geojson",collection(ok,data))
    write(ROOT/"data/rejected/transform_rejected.geojson",collection(bad,data))
    print(json.dumps({"transformed_pending":len(ok),"rejected":len(bad),"published":0}))

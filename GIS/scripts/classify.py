from copy import deepcopy
from common import *
from validate import validate

def classify(data):
    out=[]
    for original in data["features"]:
        f=deepcopy(original);p=f["properties"];tags=json.dumps(p,ensure_ascii=False).lower()
        candidate=any(word in tags for word in ("uagrm","univers","moreno"))
        p["_review"]={"status":"pendiente","candidate":candidate,"reason":"Indicio nominal u operador; requiere evidencia institucional y verificación" if candidate else "Sin evidencia suficiente de pertenencia universitaria","sports":p.get("sport","").split(";") if p.get("sport") else [],"original_tags":deepcopy(original["properties"])}
        out.append(f)
    return collection(out,data)

if __name__=="__main__":
    report=validate(RAW);data=read(RAW);invalid={r["index"] for r in report["errors"]}
    valid=collection([f for i,f in enumerate(data["features"]) if i not in invalid],data)
    classified=classify(valid)
    write(ROOT/"data/processed/classified.geojson",classified)
    write(ROOT/"data/processed/candidates.geojson",collection([f for f in classified["features"] if f["properties"]["_review"]["candidate"]],data))
    write(ROOT/"data/processed/confirmed.geojson",collection([],data))
    write(ROOT/"data/rejected/rejected.geojson",collection([f for i,f in enumerate(data["features"]) if i in invalid],data))
    write(ROOT/"data/processed/provenance_manifest.json",{"source_sha256":digest(RAW),"source":report["source"],"records":[{"osm_id":f["properties"]["@id"],**f["properties"]["_review"]} for f in classified["features"]],"rejected":report["errors"],"confirmed":0,"discarded":0,"pending":len(classified["features"])})
    print(json.dumps({"pending":len(classified["features"]),"candidates":sum(f["properties"]["_review"]["candidate"] for f in classified["features"]),"confirmed":0}))

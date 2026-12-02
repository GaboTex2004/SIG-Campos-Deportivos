import argparse
from collections import Counter
from common import *

def validate(path):
    data=read(path)
    if data.get("type")!="FeatureCollection" or not isinstance(data.get("features"),list): raise ValueError("Se requiere FeatureCollection")
    ids=Counter(f.get("properties",{}).get("@id") for f in data["features"])
    records=[]
    for i,f in enumerate(data["features"]):
        errors=issues(f)
        if ids[f.get("properties",{}).get("@id")]>1: errors.append("OSM duplicado")
        if errors: records.append({"index":i,"osm_id":f.get("id"),"errors":errors})
    return {"sha256":digest(path),"total":len(data["features"]),"valid":len(data["features"])-len(records),"invalid":len(records),"geometry_types":dict(Counter(f.get("geometry",{}).get("type") for f in data["features"])),"duplicate_ids":[i for i,n in ids.items() if n>1],"errors":records,"source":{k:v for k,v in data.items() if k!="features"}}

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--input",type=Path,default=RAW);args=parser.parse_args()
    report=validate(args.input);write(ROOT/"data/processed/validation_report.json",report);print(json.dumps(report,ensure_ascii=True))
    raise SystemExit(1 if report["invalid"] else 0)

import argparse,csv
from common import *

def export(data, target, fmt):
    features=data["features"]
    if any(f["properties"].get("_review",{}).get("status")!="confirmado" or not f["properties"]["_review"].get("evidence") for f in features): raise ValueError("Exportación académica requiere pertenencia confirmada y evidencia")
    target=Path(target);target.mkdir(parents=True,exist_ok=True)
    if fmt=="geojson": write(target/"areas.geojson",data)
    else:
        rows=[]
        for f in features:
            if issues(f) or f["geometry"]["type"]!="MultiPolygon": raise ValueError("area requiere MultiPolygon válido")
            p=f["properties"];n=p["_normalized"]
            if not n.get("codigo") or not n.get("sede"): raise ValueError("Código y sede obligatorios")
            rows.append({"CODIGO":n["codigo"],"TIPO":n.get("tipo_propuesto"),"NOMBRE":n.get("nombre"),"SEDE":n["sede"],"UNIDAD":None,"MATERIAL":n.get("material"),"CAPACIDAD":None,"ACCESO":n.get("acceso"),"NOTA":None,"VERIFICADO":p["_review"].get("verified_at"),"GRUPO":18})
        if fmt=="csv":
            fields=["CODIGO","TIPO","NOMBRE","SEDE","UNIDAD","MATERIAL","CAPACIDAD","ACCESO","NOTA","VERIFICADO","GRUPO"]
            with (target/"areas.csv").open("w",encoding="utf-8-sig",newline="") as file:
                w=csv.DictWriter(file,fieldnames=fields);w.writeheader();w.writerows(rows)
        elif rows:
            import geopandas as gpd
            from shapely.geometry import shape
            gpd.GeoDataFrame(rows,geometry=[shape(f["geometry"]) for f in features],crs="EPSG:4326").to_file(target/"areas.shp",engine="pyogrio",encoding="UTF-8")
        else: raise ValueError("No hay polígonos confirmados para Shapefile")
    write(target/"export_provenance.json",{"crs":"EPSG:4326","source_sha256":digest(RAW),"copyright":data.get("copyright"),"records":[{"osm_id":f["properties"].get("@id"),"properties":f["properties"]} for f in features]})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,default=ROOT/"data/processed/confirmed.geojson");p.add_argument("--format",choices=["geojson","csv","shapefile"],default="geojson");a=p.parse_args();export(read(a.input),ROOT/"cartography/exports",a.format)

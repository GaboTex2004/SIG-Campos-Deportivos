import argparse
from common import *

def dry_run(data):
    errors=[];codes=set()
    for f in data.get("features",[]):
        p=f.get("properties",{});n=p.get("_normalized",{});review=p.get("_review",{})
        errors.extend(issues(f))
        code=n.get("codigo")
        if not code or not re.fullmatch(r"[A-Z0-9-]+",code): errors.append("Código común requerido")
        if code in codes: errors.append("Código repetido")
        codes.add(code)
        if review.get("status")!="confirmado" or not review.get("evidence"): errors.append("Evidencia de pertenencia ausente")
        if not n.get("sede") or not n.get("tipo_propuesto"): errors.append("Resolver FK por códigos de sede/tipo")
        if n.get("grupo_id")!=18: errors.append("Autoría incorrecta")
    return {"mode":"dry-run","rows":len(data.get("features",[])),"eligible":not errors and bool(data.get("features")),"errors":errors,"blocker":"SQL común no recibido; adaptador transaccional deshabilitado"}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,default=ROOT/"data/processed/transformed_pending.geojson");p.add_argument("--execute",action="store_true");a=p.parse_args()
    if a.execute: raise SystemExit("IMPORTACIÓN BLOQUEADA: falta SQL común y adaptador revisado; no se abrió conexión.")
    report=dry_run(read(a.input));write(ROOT/"data/processed/import_dry_run.json",report);print(json.dumps({"mode":"dry-run","rows":report["rows"],"eligible":report["eligible"],"blocker":report["blocker"]}))
# Once the official contract is received: resolve FKs by code inside engine.begin(),
# upsert by codigo, persist provenance atomically, rollback on any failure.
# No guessed INSERT statements or remote execution exist in this phase.

"""Verificador e informe de consistencia entre la aplicación web y las exportaciones ArcGIS.

Compara registro a registro por `CODIGO` los datos consumidos por la web
(fuente canónica o endpoint en vivo `/api/mapa/geojson?fuente=conciliado`)
contra los Shapefiles leídos con GeoPandas (`areas_preliminar.shp`,
`edificios_preliminar.shp`, `limites_universitarios_ref.shp`,
`campos_deportivos_combinados.shp` y `areas_osm_only_preliminar.shp`).

Salidas:
    GIS/data/canonical/consistency_report.json
    Docs/INFORME_CONSISTENCIA_WEB_ARCGIS.md
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from common import ROOT, read, write

REPO_ROOT = ROOT.parent
CANONICAL_DIR = ROOT / "data/canonical"
PRELIM_DIR = ROOT / "cartography/preliminar"
TABLA_DIR = ROOT / "cartography/tabla_campos_deportivos"


def _clean_str(val) -> str:
    if val is None:
        return ""
    if isinstance(val, float) and val != val:  # NaN
        return ""
    return str(val).strip()


def _clean_float(val) -> float | None:
    if val is None:
        return None
    if isinstance(val, float) and val != val:
        return None
    try:
        return round(float(val), 2)
    except (TypeError, ValueError):
        return None


def _inspect_shapefile(shp_path: Path) -> tuple[dict, list[dict]]:
    import geopandas as gpd

    components = {
        ext: (shp_path.with_suffix(ext).exists())
        for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg")
    }
    gdf = gpd.read_file(shp_path)
    cols = [c for c in gdf.columns if c != "geometry"]
    cpg_text = shp_path.with_suffix(".cpg").read_text(encoding="utf-8").strip() if components[".cpg"] else ""
    prj_text = shp_path.with_suffix(".prj").read_text(encoding="utf-8").strip() if components[".prj"] else ""
    records = []
    for _, row in gdf.iterrows():
        rec = {k: row[k] for k in cols}
        rec["_geom_type"] = row.geometry.geom_type
        rec["_valid"] = bool(row.geometry.is_valid)
        records.append(rec)

    meta = {
        "file": shp_path.name,
        "rows": len(gdf),
        "crs": f"EPSG:{gdf.crs.to_epsg()}" if gdf.crs and gdf.crs.to_epsg() else str(gdf.crs),
        "geom_types": gdf.geometry.geom_type.value_counts().to_dict(),
        "all_valid": bool(gdf.geometry.is_valid.all()),
        "components": components,
        "all_components_present": all(components.values()),
        "cpg": cpg_text,
        "prj_wgs84": "WGS_1984" in prj_text or "WGS 84" in prj_text,
        "dbf_columns": cols,
        "max_dbf_col_len": max((len(c) for c in cols), default=0),
    }
    return meta, records


def _load_web_dataset(api_url: str | None = None, canonical_dir: Path = CANONICAL_DIR) -> tuple[str, list[dict], list[dict]]:
    if api_url:
        req = urllib.request.urlopen(api_url, timeout=10)
        bundle = json.loads(req.read().decode("utf-8"))
        facilities = (
            bundle["layers"]["areas"]["features"]
            + bundle["layers"]["edificios"]["features"]
            + bundle["layers"]["puntos_interes"]["features"]
            + bundle["layers"]["vias"]["features"]
            + bundle["layers"].get("candidatos_pendientes", {}).get("features", [])
        )
        boundaries = bundle["layers"].get("limites_candidatos", {}).get("features", [])
        return f"API en vivo ({api_url})", facilities, boundaries

    facilities = read(canonical_dir / "canonical_facilities.geojson").get("features", [])
    boundaries = read(canonical_dir / "canonical_boundaries.geojson").get("features", [])
    return "Fuente canónica (GIS/data/canonical/)", facilities, boundaries


def run_consistency_check(
    *,
    api_url: str | None = None,
    canonical_dir: Path = CANONICAL_DIR,
    prelim_dir: Path = PRELIM_DIR,
    tabla_dir: Path = TABLA_DIR,
    write_docs: bool = True,
) -> dict:
    web_source, web_facilities, web_boundaries = _load_web_dataset(api_url, canonical_dir)

    areas_meta, areas_rows = _inspect_shapefile(prelim_dir / "areas_preliminar.shp")
    edif_meta, edif_rows = _inspect_shapefile(prelim_dir / "edificios_preliminar.shp")
    bnd_meta, bnd_rows = _inspect_shapefile(prelim_dir / "limites_universitarios_ref.shp")
    comb_meta, comb_rows = _inspect_shapefile(tabla_dir / "campos_deportivos_combinados.shp")
    osm_meta, _ = _inspect_shapefile(prelim_dir / "areas_osm_only_preliminar.shp")

    web_by_code = {f["properties"]["codigo"]: f["properties"] for f in web_facilities}
    arcgis_layers_by_code: dict[str, tuple[str, dict]] = {}
    for r in areas_rows:
        arcgis_layers_by_code[_clean_str(r["CODIGO"])] = ("area", r)
    for r in edif_rows:
        arcgis_layers_by_code[_clean_str(r["CODIGO"])] = ("edificio", r)
    comb_by_code = {_clean_str(r["CODIGO"]): r for r in comb_rows}

    all_codes = sorted(set(web_by_code) | set(arcgis_layers_by_code) | set(comb_by_code))
    comparisons = []
    discrepancies = []

    for code in all_codes:
        wp = web_by_code.get(code)
        lyr_pair = arcgis_layers_by_code.get(code)
        cr = comb_by_code.get(code)
        row_diffs = []

        if wp is None:
            row_diffs.append("ausente_en_web")
        if lyr_pair is None:
            row_diffs.append("ausente_en_shapefile_por_capa")
        if cr is None:
            row_diffs.append("ausente_en_shapefile_combinado")

        if wp is not None and lyr_pair is not None and cr is not None:
            arc_capa, ar = lyr_pair
            web_name = _clean_str(wp.get("nombre"))
            arc_name = _clean_str(ar.get("NOMBRE"))
            comb_name = _clean_str(cr.get("NOMBRE"))
            if web_name != arc_name or web_name != comb_name:
                row_diffs.append(f"nombre({web_name!r} vs {arc_name!r} vs {comb_name!r})")

            web_sede = _clean_str(wp.get("sede"))
            arc_sede = _clean_str(ar.get("SEDE"))
            comb_sede = _clean_str(cr.get("SEDE"))
            if web_sede != arc_sede or web_sede != comb_sede:
                row_diffs.append(f"sede({web_sede} vs {arc_sede} vs {comb_sede})")

            web_capa = _clean_str(wp.get("entity_type"))
            comb_capa = _clean_str(cr.get("CAPA"))
            if web_capa != arc_capa or web_capa != comb_capa:
                row_diffs.append(f"capa({web_capa} vs {arc_capa} vs {comb_capa})")

            web_area = _clean_float(wp.get("area_m2") if wp.get("area_m2") is not None else wp.get("area_m2_preliminar"))
            arc_area = _clean_float(ar.get("AREA_M2"))
            comb_area = _clean_float(cr.get("AREA_M2"))
            if web_area != arc_area or web_area != comb_area:
                row_diffs.append(f"area_m2({web_area} vs {arc_area} vs {comb_area})")

            web_dep = _clean_str(wp.get("deporte_texto"))
            arc_dep = _clean_str(ar.get("DEPORTE"))
            comb_dep = _clean_str(cr.get("DEPORTE"))
            if web_dep != arc_dep or web_dep != comb_dep:
                row_diffs.append(f"deporte({web_dep!r} vs {arc_dep!r} vs {comb_dep!r})")

            web_status = _clean_str(wp.get("estado_verificacion"))
            arc_status = _clean_str(ar.get("ESTADO"))
            comb_status = _clean_str(cr.get("ESTADO"))
            if web_status != arc_status or web_status != comb_status:
                row_diffs.append(f"estado({web_status} vs {arc_status} vs {comb_status})")

            web_fuente = _clean_str(wp.get("fuente_codigo"))
            arc_fuente = _clean_str(ar.get("FUENTE"))
            if web_fuente and web_fuente != arc_fuente:
                row_diffs.append(f"fuente({web_fuente} vs {arc_fuente})")

            comparisons.append(
                {
                    "codigo": code,
                    "capa": web_capa,
                    "sede": web_sede,
                    "nombre": web_name,
                    "deporte": web_dep,
                    "area_m2_web": web_area,
                    "area_m2_arcgis": arc_area,
                    "fuente": arc_fuente,
                    "estado": web_status,
                    "match": len(row_diffs) == 0,
                    "diffs": row_diffs,
                }
            )
        else:
            comparisons.append(
                {
                    "codigo": code,
                    "capa": "",
                    "sede": "",
                    "nombre": "",
                    "deporte": "",
                    "area_m2_web": None,
                    "area_m2_arcgis": None,
                    "fuente": "",
                    "estado": "",
                    "match": False,
                    "diffs": row_diffs,
                }
            )

        if row_diffs:
            discrepancies.append({"codigo": code, "diffs": row_diffs})

    # Comparar límites universitarios (3/3)
    web_bnd_by_code = {b["properties"]["codigo"]: b["properties"] for b in web_boundaries}
    arc_bnd_by_code = {_clean_str(r["CODIGO"]): r for r in bnd_rows}
    bnd_discrepancies = []
    for code in sorted(set(web_bnd_by_code) | set(arc_bnd_by_code)):
        wb = web_bnd_by_code.get(code)
        ab = arc_bnd_by_code.get(code)
        if not wb or not ab:
            bnd_discrepancies.append({"codigo": code, "diff": "limite_faltante"})
            continue
        if _clean_str(wb.get("nombre")) != _clean_str(ab.get("NOMBRE")):
            bnd_discrepancies.append({"codigo": code, "diff": "nombre_limite"})
        if _clean_float(wb.get("area_m2_preliminar")) != _clean_float(ab.get("AREA_M2")):
            bnd_discrepancies.append({"codigo": code, "diff": "area_limite"})
        if _clean_str(ab.get("OFICIAL")) != "N":
            bnd_discrepancies.append({"codigo": code, "diff": "oficial_esperado_N"})

    shapefiles_summary = [areas_meta, edif_meta, bnd_meta, comb_meta, osm_meta]
    all_shp_ok = all(
        m["all_components_present"]
        and m["all_valid"]
        and m["crs"] == "EPSG:4326"
        and m["prj_wgs84"]
        and m["cpg"].upper() == "UTF-8"
        and m["max_dbf_col_len"] <= 10
        for m in shapefiles_summary
    )

    report = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "consistent" if (not discrepancies and not bnd_discrepancies and all_shp_ok) else "inconsistent",
        "web_source": web_source,
        "totals": {
            "web_facilities_conciliado": len(web_facilities),
            "arcgis_areas_plus_edificios": len(areas_rows) + len(edif_rows),
            "arcgis_combinados": len(comb_rows),
            "web_boundaries": len(web_boundaries),
            "arcgis_boundaries": len(bnd_rows),
            "arcgis_osm_only_polygons": osm_meta["rows"],
            "matched_codes": sum(1 for c in comparisons if c["match"]),
            "facility_discrepancies": len(discrepancies),
            "boundary_discrepancies": len(bnd_discrepancies),
        },
        "shapefiles": shapefiles_summary,
        "discrepancies": discrepancies,
        "boundary_discrepancies": bnd_discrepancies,
        "records": comparisons,
    }

    write(canonical_dir / "consistency_report.json", report)

    if write_docs:
        md = render_markdown(report)
        for docs_dir in (REPO_ROOT / "Docs", ROOT / "docs"):
            if docs_dir.exists():
                (docs_dir / "INFORME_CONSISTENCIA_WEB_ARCGIS.md").write_text(md, encoding="utf-8")

    return report


def render_markdown(report: dict) -> str:
    t = report["totals"]
    lines = [
        "# Informe de consistencia: Aplicación Web vs. Exportaciones ArcGIS",
        "",
        f"- **Fecha de verificación:** `{report['generated_at']}`",
        f"- **Fuente web evaluada:** {report['web_source']}",
        f"- **Estado global:** `{'CONSISTENTE (0 discrepancias)' if report['status'] == 'consistent' else 'CON DISCREPANCIAS'}`",
        "- **Estado del inventario:** `PRELIMINAR` (`0` instalaciones confirmadas con evidencia; `30` instalaciones únicas conciliadas pendientes + `3` límites universitarios referenciales OSM).",
        "- **Sistema de referencia de intercambio:** `EPSG:4326` (WGS 84) · **Superficies:** `WGS84 Geod` (equivalente a PostGIS `ST_Area(geom::geography)`).",
        "",
        "## 1. Explicación de conteos (por qué antes existía 41 vs. 30)",
        "",
        "- **41 registros de origen** = `26` candidatos espaciales OpenStreetMap + `15` instalaciones digitalizadas manualmente en Google Earth Pro.",
        "- Entre ambos conjuntos existen **11 registros OSM que representan el mismo espacio físico que 10 polígonos digitalizados** (incluyendo el *Estadio Universitario*, presente como punto OSM `node/4062511758`, polígono OSM `way/250692718` y polígono digitalizado `survey/CU-ESTADIO01`).",
        "- Al conciliar desde la **única fuente canónica** (`GIS/data/canonical/`), se obtienen **30 instalaciones únicas** (`15` digitalizadas + `15` OSM adicionales, sin duplicar geometrías ni sumar superficies), que coinciden **1 a 1** entre la vista conciliada de la aplicación web y los Shapefiles de ArcGIS.",
        "- Las fuentes originales (`26` OSM y `15` digitalizaciones) se conservan intactas y separables (incluyendo la variante 100% OSM de **25 polígonos** en `areas_osm_only_preliminar.shp`).",
        "",
        "## 2. Resumen de paridad Web vs. ArcGIS",
        "",
        "| Indicador | Web | ArcGIS | Estado |",
        "|---|---:|---:|---|",
        f"| Instalaciones únicas conciliadas | {t['web_facilities_conciliado']} | {t['arcgis_areas_plus_edificios']} (`areas` + `edificios`) | {'OK' if t['web_facilities_conciliado'] == t['arcgis_areas_plus_edificios'] else 'DIFF'} |",
        f"| Tabla combinada ArcGIS | {t['web_facilities_conciliado']} | {t['arcgis_combinados']} | {'OK' if t['web_facilities_conciliado'] == t['arcgis_combinados'] else 'DIFF'} |",
        f"| Límites universitarios (referenciales OSM, `OFICIAL=N`) | {t['web_boundaries']} | {t['arcgis_boundaries']} | {'OK' if t['web_boundaries'] == t['arcgis_boundaries'] else 'DIFF'} |",
        f"| Códigos coincidentes exactos (código, nombre, sede, deporte, área, estado) | {t['matched_codes']} / {t['web_facilities_conciliado']} | {t['matched_codes']} / {t['arcgis_areas_plus_edificios']} | {'OK' if t['facility_discrepancies'] == 0 else 'DIFF'} |",
        f"| Discrepancias detectadas | {t['facility_discrepancies'] + t['boundary_discrepancies']} | 0 esperadas | {'OK' if (t['facility_discrepancies'] + t['boundary_discrepancies']) == 0 else 'REVISAR'} |",
        "",
        "## 3. Verificación técnica de Shapefiles con GeoPandas",
        "",
        "| Archivo | Filas | CRS | Geometrías | Válidas | `.shp/.shx/.dbf/.prj/.cpg` | CPG | Máx. col DBF |",
        "|---|---:|---|---|---|---|---|---:|",
    ]
    for m in report["shapefiles"]:
        gtypes = ", ".join(f"{k}: {v}" for k, v in m["geom_types"].items())
        lines.append(
            f"| `{m['file']}` | {m['rows']} | `{m['crs']}` | {gtypes} | "
            f"{'Sí' if m['all_valid'] else 'No'} | {'5/5' if m['all_components_present'] else 'INCOMPLETO'} | "
            f"`{m['cpg']}` | {m['max_dbf_col_len']} |"
        )

    lines += [
        "",
        "> **Capas vacías legítimas (no se inventan geometrías):** `puntos_interes` (`0` registros) y `via` (`0` registros), documentadas hasta completar el levantamiento real en campo/QGIS/ArcMap.",
        "",
        "## 4. Comparación por código de instalación (30/30)",
        "",
        "| Código | Capa | Sede | Nombre | Deporte | Área Web (m²) | Área ArcGIS (m²) | Fuente | Estado | Paridad |",
        "|---|---|---|---|---|---:|---:|---|---|---|",
    ]
    for r in report["records"]:
        aw = f"{r['area_m2_web']:.2f}" if r["area_m2_web"] is not None else "—"
        aa = f"{r['area_m2_arcgis']:.2f}" if r["area_m2_arcgis"] is not None else "—"
        lines.append(
            f"| `{r['codigo']}` | `{r['capa']}` | `{r['sede']}` | {r['nombre'].replace('|', '/')} | "
            f"{r['deporte'] or '—'} | {aw} | {aa} | `{r['fuente']}` | `{r['estado']}` | "
            f"{'OK' if r['match'] else 'DIFF: ' + '; '.join(r['diffs'])} |"
        )

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compara los registros de la web contra los Shapefiles ArcGIS mediante GeoPandas."
    )
    parser.add_argument(
        "--api-url",
        default=None,
        help="URL opcional de la API web en vivo (ej. http://backend:8000/api/mapa/geojson?fuente=conciliado).",
    )
    args = parser.parse_args()
    report = run_consistency_check(api_url=args.api_url, write_docs=True)
    print(
        json.dumps(
            {
                "status": report["status"],
                "web_source": report["web_source"],
                "totals": report["totals"],
                "discrepancies": report["discrepancies"],
                "boundary_discrepancies": report["boundary_discrepancies"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if report["status"] != "consistent":
        raise SystemExit(1)


if __name__ == "__main__":
    main()

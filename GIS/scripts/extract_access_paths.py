"""Extracción controlada de accesos (Point) y senderos/vías (LineString) vía Overpass API.

Limita estrictamente la consulta a los recintos universitarios UAGRM (Campus, Ciudad
Universitaria y El Vallecito) con un margen acotado (~60 m), sin descargar toda Santa Cruz.

Reglas estrictas:
- Guarda la consulta Overpass exacta y un archivo raw independiente en
  `GIS/data/raw/access_paths/` (nunca modifica los archivos raw deportivos originales).
- Utiliza `Point` para accesos (`entrance`, `barrier=gate`) y `LineString` para senderos/vías
  (`highway=footway|path|pedestrian|steps|service`). Nunca inventa coordenadas ni buffers.
- Todos los resultados permanecen `pendiente` hasta verificación humana en campo o GIS.
- Calcula distancia real en EPSG:32720 al recinto y a la instalación deportiva más cercana,
  más longitud geodésica real (`WGS84 Geod`) para líneas.

Uso:
    docker compose run --rm gis python scripts/extract_access_paths.py
    docker compose run --rm gis python scripts/extract_access_paths.py --offline-raw
"""

from __future__ import annotations

import argparse
import csv
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from pyproj import Geod, Transformer
from shapely.geometry import LineString, Point, mapping, shape
from shapely.ops import transform as shapely_transform

from common import (
    BOUNDARIES_RAW,
    DEFAULT_METRIC_EPSG,
    REVIEW_DIR,
    ROOT,
    digest,
    read,
    write,
)

RAW_AP_DIR = ROOT / "data/raw/access_paths"
RAW_AP_FILE = RAW_AP_DIR / "accesos_senderos_osm_raw.geojson"
QUERY_AP_FILE = RAW_AP_DIR / "overpass_access_paths.ql"
REVIEW_AP_DIR = REVIEW_DIR / "access_paths"
CANONICAL_FACILITIES = ROOT / "data/canonical/canonical_facilities.geojson"

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
]

BOUNDARY_TO_SEDE = {
    "Campus Universitario Universidad Autónoma Gabriel René Moreno": "CAMPUS",
    "Ciudadela Universitaria UAGRM": "CU",
    "UAGRM El Vallecito": "VALLECITO",
}

_TO_UTM20S = Transformer.from_crs("EPSG:4326", f"EPSG:{DEFAULT_METRIC_EPSG}", always_xy=True)
_WGS84_GEOD = Geod(ellps="WGS84")


def _geodesic_length_m(geom_dict: dict) -> float | None:
    if geom_dict.get("type") != "LineString":
        return None
    coords = geom_dict.get("coordinates") or []
    if len(coords) < 2:
        return None
    lons = [pt[0] for pt in coords]
    lats = [pt[1] for pt in coords]
    return round(abs(_WGS84_GEOD.line_length(lons, lats)), 2)


def _to_utm(geom_obj):
    return shapely_transform(_TO_UTM20S.transform, geom_obj)


def _load_sede_boxes(boundaries_path: Path = BOUNDARIES_RAW, pad_deg: float = 0.0006) -> list[dict]:
    """Calcula bboxes acotados (~60 m de margen) para las 3 sedes universitarias."""
    fc = read(boundaries_path)
    boxes = []
    for feat in fc.get("features", []):
        name = feat.get("properties", {}).get("name") or feat.get("id") or ""
        sede = BOUNDARY_TO_SEDE.get(name, name)
        geom = shape(feat["geometry"])
        minx, miny, maxx, maxy = geom.bounds
        boxes.append(
            {
                "sede": sede,
                "nombre": name,
                "osm_id": feat.get("id") or feat.get("properties", {}).get("@id"),
                "geom": geom,
                "geom_utm": _to_utm(geom),
                "bbox_overpass": (
                    round(miny - pad_deg, 6),
                    round(minx - pad_deg, 6),
                    round(maxy + pad_deg, 6),
                    round(maxx + pad_deg, 6),
                ),
            }
        )
    return boxes


def build_overpass_query(boxes: list[dict]) -> str:
    clauses = []
    for b in boxes:
        s, w, n, e = b["bbox_overpass"]
        bb = f"{s},{w},{n},{e}"
        clauses.append(f'  // Sede {b["sede"]}: {b["nombre"]}')
        clauses.append(f'  node["entrance"]({bb});')
        clauses.append(f'  node["barrier"="gate"]({bb});')
        clauses.append(f'  way["highway"~"^(footway|path|pedestrian|steps|service)$"]({bb});')
    body = "\n".join(clauses)
    return (
        "[out:json][timeout:45];\n"
        "(\n"
        f"{body}\n"
        ");\n"
        "out body geom;\n"
    )


def fetch_overpass_json(query: str) -> tuple[dict, str]:
    payload = urllib.parse.urlencode({"data": query}).encode("utf-8")
    last_err = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            req = urllib.request.Request(
                endpoint,
                data=payload,
                headers={
                    "User-Agent": "SIG-Deportivo-UAGRM-G18/1.0 (academico INF442-SA)",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
            with urllib.request.urlopen(req, timeout=50) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and "elements" in data:
                    return data, endpoint
        except Exception as exc:
            last_err = f"{endpoint}: {exc}"
    raise RuntimeError(f"No se pudo consultar Overpass API: {last_err}")


def overpass_elements_to_geojson(
    overpass_json: dict,
    *,
    endpoint: str,
    fetched_at: str,
    query_file: str,
) -> dict:
    """Convierte elementos Overpass (`out body geom`) a GeoJSON Point/LineString sin duplicados."""
    seen: set[str] = set()
    features: list[dict] = []

    for el in overpass_json.get("elements", []):
        etype = el.get("type")
        eid = el.get("id")
        if etype not in {"node", "way"} or eid is None:
            continue
        rec_id = f"{etype}/{eid}"
        if rec_id in seen:
            continue
        tags = el.get("tags") or {}
        if not tags:
            continue

        if etype == "node":
            lat, lon = el.get("lat"), el.get("lon")
            if lat is None or lon is None:
                continue
            geom = {"type": "Point", "coordinates": [float(lon), float(lat)]}
        else:
            raw_geom = el.get("geometry") or []
            coords = [
                [float(pt["lon"]), float(pt["lat"])]
                for pt in raw_geom
                if "lon" in pt and "lat" in pt
            ]
            if len(coords) < 2:
                continue
            geom = {"type": "LineString", "coordinates": coords}

        seen.add(rec_id)
        props = {"@id": rec_id, **tags}
        features.append({"type": "Feature", "id": rec_id, "properties": props, "geometry": geom})

    return {
        "type": "FeatureCollection",
        "name": "accesos_senderos_osm_raw",
        "crs": "EPSG:4326",
        "copyright": "OpenStreetMap contributors, ODbL",
        "source": f"Overpass API ({endpoint})",
        "fetched_at": fetched_at,
        "query_file": query_file,
        "features": features,
    }


def _classify_point_type(tags: dict) -> str:
    if tags.get("entrance"):
        return "ENTRADA"
    if tags.get("barrier") == "gate":
        return "ENTRADA"
    return "ENTRADA"


def _classify_via_type(tags: dict) -> str:
    hw = str(tags.get("highway") or "").lower()
    if hw == "steps":
        return "SENDERO"
    if hw == "pedestrian":
        return "ACERA"
    if hw == "footway":
        if str(tags.get("footway") or "").lower() == "sidewalk":
            return "ACERA"
        return "SENDERO"
    if hw == "path":
        return "SENDERO"
    if hw == "service":
        return "VIA_INTERNA"
    return "SENDERO"


def classify_access_and_paths(
    raw_fc: dict,
    *,
    boundaries_path: Path = BOUNDARIES_RAW,
    facilities_path: Path = CANONICAL_FACILITIES,
    out_dir: Path = REVIEW_AP_DIR,
    max_boundary_dist_m: float = 40.0,
    max_facility_dist_m: float = 150.0,
) -> dict:
    """Valida, clasifica y cruza accesos (Point) y senderos (LineString) contra sedes e instalaciones.

    Mantiene TODOS los registros en `pendiente` (cercanía != pertenencia UAGRM).
    """
    import geopandas as gpd

    boxes = _load_sede_boxes(boundaries_path)
    fac_fc = read(facilities_path) if facilities_path.exists() else {"features": []}
    fac_utms = [
        (
            f["properties"].get("codigo") or f.get("id"),
            f["properties"].get("sede") or "",
            _to_utm(shape(f["geometry"])),
        )
        for f in fac_fc.get("features", [])
    ]

    points_work = []
    lines_work = []
    invalid_count = 0
    exterior_skipped = 0

    for feat in raw_fc.get("features", []):
        geom_dict = feat.get("geometry") or {}
        gtype = geom_dict.get("type")
        if gtype not in {"Point", "LineString"}:
            continue
        geom_obj = shape(geom_dict)
        if geom_obj.is_empty or not geom_obj.is_valid:
            invalid_count += 1
            continue
        if gtype == "LineString" and not isinstance(geom_obj, LineString):
            invalid_count += 1
            continue
        if gtype == "Point" and not isinstance(geom_obj, Point):
            invalid_count += 1
            continue

        geom_utm = _to_utm(geom_obj)

        # Relación con el límite universitario más cercano
        best_sede = None
        best_bnd_dist = float("inf")
        best_rel = "exterior"
        for b in boxes:
            if b["geom_utm"].contains(geom_utm):
                best_sede = b["sede"]
                best_bnd_dist = 0.0
                best_rel = "contenido"
                break
            if b["geom_utm"].intersects(geom_utm):
                best_sede = b["sede"]
                best_bnd_dist = 0.0
                best_rel = "intersectado"
                break
            d = geom_utm.distance(b["geom_utm"])
            if d < best_bnd_dist:
                best_bnd_dist = d
                best_sede = b["sede"]
                best_rel = "cercano"

        if best_bnd_dist > max_boundary_dist_m:
            exterior_skipped += 1
            continue

        # Instalación deportiva más cercana (referencial)
        nearest_fac = None
        nearest_fac_dist = float("inf")
        for fcode, _fsede, futm in fac_utms:
            d = geom_utm.distance(futm)
            if d < nearest_fac_dist:
                nearest_fac_dist = d
                nearest_fac = fcode

        tags = feat.get("properties") or {}
        osm_id = str(feat.get("id") or tags.get("@id") or "")

        if gtype == "Point":
            tipo = _classify_point_type(tags)
            ent_tag = tags.get("entrance") or tags.get("barrier") or ""
            props = {
                "record_id": osm_id,
                "osm_id": osm_id,
                "entity_type": "punto_interes",
                "sede": best_sede,
                "tipo": tipo,
                "nombre": tags.get("name") or f"Acceso candidato ({ent_tag or 'OSM'})",
                "etiqueta": f"entrance={tags['entrance']}" if tags.get("entrance") else f"barrier={tags.get('barrier', '')}",
                "acceso": tags.get("access") or "",
                "rel_sede": best_rel,
                "dist_sed_m": round(best_bnd_dist, 2),
                "inst_cerc": nearest_fac or "",
                "dist_ins_m": round(nearest_fac_dist, 2) if nearest_fac else None,
                "cerca_dep": "S" if nearest_fac_dist <= max_facility_dist_m else "N",
                "estado": "pendiente",
                "fuente": "OSM_ODBL",
                "grupo": 18,
            }
            points_work.append({"type": "Feature", "id": osm_id, "properties": props, "geometry": geom_dict})
        else:
            tipo = _classify_via_type(tags)
            hw = str(tags.get("highway") or "")
            length_m = _geodesic_length_m(geom_dict)
            props = {
                "record_id": osm_id,
                "osm_id": osm_id,
                "entity_type": "via",
                "sede": best_sede,
                "tipo": tipo,
                "nombre": tags.get("name") or f"Vía/sendero candidato ({hw})",
                "highway": hw,
                "superficie": tags.get("surface") or "",
                "acceso": tags.get("access") or "",
                "long_m": length_m,
                "rel_sede": best_rel,
                "dist_sed_m": round(best_bnd_dist, 2),
                "inst_cerc": nearest_fac or "",
                "dist_ins_m": round(nearest_fac_dist, 2) if nearest_fac else None,
                "cerca_dep": "S" if nearest_fac_dist <= max_facility_dist_m else "N",
                "estado": "pendiente",
                "fuente": "OSM_ODBL",
                "grupo": 18,
            }
            lines_work.append({"type": "Feature", "id": osm_id, "properties": props, "geometry": geom_dict})

    out_dir.mkdir(parents=True, exist_ok=True)

    # Exportar candidatos Point y LineString en GeoJSON, CSV y Shapefile de trabajo (EPSG:4326)
    write(
        out_dir / "candidatos_accesos_osm_work.geojson",
        {
            "type": "FeatureCollection",
            "name": "candidatos_accesos_osm_work",
            "crs": "EPSG:4326",
            "status": "PRELIMINAR_PENDIENTE_VERIFICACION",
            "features": points_work,
        },
    )
    write(
        out_dir / "candidatos_senderos_osm_work.geojson",
        {
            "type": "FeatureCollection",
            "name": "candidatos_senderos_osm_work",
            "crs": "EPSG:4326",
            "status": "PRELIMINAR_PENDIENTE_VERIFICACION",
            "features": lines_work,
        },
    )

    pt_cols = [
        "OSM_ID", "SEDE", "TIPO", "NOMBRE", "ETIQUETA", "ACCESO",
        "REL_SEDE", "DIST_SED", "INST_CERC", "DIST_INS", "CERCA_DEP", "ESTADO", "FUENTE", "GRUPO",
    ]
    via_cols = [
        "OSM_ID", "SEDE", "TIPO", "NOMBRE", "HIGHWAY", "SUPERF", "ACCESO",
        "LONG_M", "REL_SEDE", "DIST_SED", "INST_CERC", "DIST_INS", "CERCA_DEP", "ESTADO", "FUENTE", "GRUPO",
    ]

    if points_work:
        pt_rows = [
            {
                "OSM_ID": f["properties"]["osm_id"],
                "SEDE": f["properties"]["sede"],
                "TIPO": f["properties"]["tipo"],
                "NOMBRE": f["properties"]["nombre"],
                "ETIQUETA": f["properties"]["etiqueta"],
                "ACCESO": f["properties"]["acceso"],
                "REL_SEDE": f["properties"]["rel_sede"],
                "DIST_SED": f["properties"]["dist_sed_m"],
                "INST_CERC": f["properties"]["inst_cerc"],
                "DIST_INS": f["properties"]["dist_ins_m"],
                "CERCA_DEP": f["properties"]["cerca_dep"],
                "ESTADO": f["properties"]["estado"],
                "FUENTE": f["properties"]["fuente"],
                "GRUPO": 18,
            }
            for f in points_work
        ]
        with (out_dir / "candidatos_accesos_osm_work.csv").open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=pt_cols)
            w.writeheader()
            w.writerows(pt_rows)
        gpd.GeoDataFrame(
            pt_rows,
            geometry=[shape(f["geometry"]) for f in points_work],
            crs="EPSG:4326",
        ).to_file(out_dir / "candidatos_accesos_osm_work.shp", engine="pyogrio", encoding="UTF-8")

    if lines_work:
        via_rows = [
            {
                "OSM_ID": f["properties"]["osm_id"],
                "SEDE": f["properties"]["sede"],
                "TIPO": f["properties"]["tipo"],
                "NOMBRE": f["properties"]["nombre"],
                "HIGHWAY": f["properties"]["highway"],
                "SUPERF": f["properties"]["superficie"],
                "ACCESO": f["properties"]["acceso"],
                "LONG_M": f["properties"]["long_m"],
                "REL_SEDE": f["properties"]["rel_sede"],
                "DIST_SED": f["properties"]["dist_sed_m"],
                "INST_CERC": f["properties"]["inst_cerc"],
                "DIST_INS": f["properties"]["dist_ins_m"],
                "CERCA_DEP": f["properties"]["cerca_dep"],
                "ESTADO": f["properties"]["estado"],
                "FUENTE": f["properties"]["fuente"],
                "GRUPO": 18,
            }
            for f in lines_work
        ]
        with (out_dir / "candidatos_senderos_osm_work.csv").open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=via_cols)
            w.writeheader()
            w.writerows(via_rows)
        gpd.GeoDataFrame(
            via_rows,
            geometry=[shape(f["geometry"]) for f in lines_work],
            crs="EPSG:4326",
        ).to_file(out_dir / "candidatos_senderos_osm_work.shp", engine="pyogrio", encoding="UTF-8")

    def _by_sede(feats):
        out = {}
        for f in feats:
            s = f["properties"]["sede"] or "EXT"
            out[s] = out.get(s, 0) + 1
        return out

    report = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "PRELIMINAR_PENDIENTE_VERIFICACION",
        "warning": "Cercanía o contención espacial en OSM NO confirma pertenencia ni uso deportivo UAGRM. Todos los candidatos permanecen en estado 'pendiente'.",
        "raw_source": raw_fc.get("source"),
        "fetched_at": raw_fc.get("fetched_at"),
        "raw_total_features": len(raw_fc.get("features", [])),
        "invalid_rejected": invalid_count,
        "exterior_skipped": exterior_skipped,
        "max_boundary_dist_m": max_boundary_dist_m,
        "max_facility_dist_m": max_facility_dist_m,
        "counts": {
            "accesos_point_total": len(points_work),
            "accesos_point_cerca_deporte": sum(1 for f in points_work if f["properties"]["cerca_dep"] == "S"),
            "accesos_point_by_sede": _by_sede(points_work),
            "senderos_linestring_total": len(lines_work),
            "senderos_linestring_cerca_deporte": sum(1 for f in lines_work if f["properties"]["cerca_dep"] == "S"),
            "senderos_linestring_by_sede": _by_sede(lines_work),
            "confirmed": 0,
        },
        "files": {
            "points_geojson": "candidatos_accesos_osm_work.geojson",
            "lines_geojson": "candidatos_senderos_osm_work.geojson",
            "points_shp": "candidatos_accesos_osm_work.shp" if points_work else None,
            "lines_shp": "candidatos_senderos_osm_work.shp" if lines_work else None,
        },
    }
    write(out_dir / "access_paths_report.json", report)

    guide_md = (
        "# Accesos (`Point`) y Senderos/Vías (`LineString`) — Extracción OSM y Guía de Verificación\n\n"
        f"- **Fecha de extracción:** `{report['fetched_at'] or report['generated_at']}`\n"
        f"- **Fuente:** `{report['raw_source']}` (OpenStreetMap ODbL)\n"
        f"- **Consulta guardada:** `GIS/data/raw/access_paths/overpass_access_paths.ql`\n"
        f"- **Archivo raw inmutable independiente:** `GIS/data/raw/access_paths/accesos_senderos_osm_raw.geojson`\n"
        f"- **Estado:** `PRELIMINAR / PENDIENTE` (`0` confirmados; ningún camino cercano se asume automáticamente de la UAGRM).\n\n"
        "## Resultados obtenidos\n\n"
        f"- **Accesos candidatos (`Point` — `entrance` / `barrier=gate` dentro o ≤ {int(max_boundary_dist_m)} m del límite):** "
        f"`{report['counts']['accesos_point_total']}` (`{report['counts']['accesos_point_cerca_deporte']}` a ≤ {int(max_facility_dist_m)} m de instalaciones deportivas) · por sede: `{report['counts']['accesos_point_by_sede']}`.\n"
        f"- **Senderos y vías candidatas (`LineString` — `footway|path|pedestrian|steps|service` dentro o ≤ {int(max_boundary_dist_m)} m del límite):** "
        f"`{report['counts']['senderos_linestring_total']}` (`{report['counts']['senderos_linestring_cerca_deporte']}` a ≤ {int(max_facility_dist_m)} m de instalaciones deportivas) · por sede: `{report['counts']['senderos_linestring_by_sede']}`.\n"
        f"- **Geometrías inválidas rechazadas:** `{invalid_count}` · **Exteriores descartados (> {int(max_boundary_dist_m)} m):** `{exterior_skipped}`.\n\n"
        "## Capas de trabajo generadas (`GIS/data/review/access_paths/`)\n\n"
        "- `candidatos_accesos_osm_work.{geojson,csv,shp}` — puntos (`Point`, `EPSG:4326`), sin buffers inventados.\n"
        "- `candidatos_senderos_osm_work.{geojson,csv,shp}` — ejes lineales (`LineString`, `EPSG:4326`), con longitud geodésica real (`LONG_M`).\n\n"
        "## Cómo verificar y digitalizar accesos/senderos faltantes en ArcMap 10.8 / QGIS\n\n"
        "1. Abrir `candidatos_accesos_osm_work.shp` y `candidatos_senderos_osm_work.shp` junto con `areas_preliminar.shp` y `edificios_preliminar.shp`.\n"
        "2. Filtrar inicialmente `CERCA_DEP = 'S'` y `REL_SEDE IN ('contenido', 'intersectado')` para revisar accesos y senderos ligados a campos deportivos.\n"
        "3. Conservar únicamente los accesos reales (`CU-ENT01`, `CAMPUS-ENT01`, etc.) y senderos peatonales reales (`CU-V001`, etc.) verificados en campo; borrar calles externas municipales.\n"
        "4. Si faltan entradas o pasillos hacia una cancha/coliseo, digitalizar `Point` exacto en el umbral real y `LineString` siguiendo el eje real (con *snapping* en cruces; jamás convertir polígonos en vías ni crear buffers).\n"
        "5. Importar al flujo controlado de revisión (dry-run primero):\n"
        "```powershell\n"
        "docker compose run --rm gis python scripts/review.py import-arcgis --input <accesos_verificados.shp> --entity-type punto_interes --reviewer g18-campo\n"
        "docker compose run --rm gis python scripts/review.py import-arcgis --input <senderos_verificados.shp> --entity-type via --reviewer g18-campo\n"
        "```\n"
    )
    (out_dir / "GUIA_ACCESOS_Y_SENDEROS.md").write_text(guide_md, encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extrae accesos (Point) y senderos/vías (LineString) OSM en los recintos UAGRM vía Overpass."
    )
    parser.add_argument(
        "--offline-raw",
        action="store_true",
        help="Reprocesa el archivo raw ya descargado sin consultar internet.",
    )
    parser.add_argument("--max-boundary-dist-m", type=float, default=40.0)
    parser.add_argument("--max-facility-dist-m", type=float, default=150.0)
    args = parser.parse_args()

    RAW_AP_DIR.mkdir(parents=True, exist_ok=True)
    boxes = _load_sede_boxes()
    query = build_overpass_query(boxes)
    QUERY_AP_FILE.write_text(query, encoding="utf-8")

    if args.offline_raw:
        if not RAW_AP_FILE.exists():
            raise FileNotFoundError(f"No existe {RAW_AP_FILE} para modo --offline-raw")
        raw_fc = read(RAW_AP_FILE)
    else:
        fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ov_json, endpoint = fetch_overpass_json(query)
        raw_fc = overpass_elements_to_geojson(
            ov_json,
            endpoint=endpoint,
            fetched_at=fetched_at,
            query_file="GIS/data/raw/access_paths/overpass_access_paths.ql",
        )
        write(RAW_AP_FILE, raw_fc)

    report = classify_access_and_paths(
        raw_fc,
        max_boundary_dist_m=args.max_boundary_dist_m,
        max_facility_dist_m=args.max_facility_dist_m,
    )
    report["raw_sha256"] = digest(RAW_AP_FILE) if RAW_AP_FILE.exists() else None
    write(REVIEW_AP_DIR / "access_paths_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

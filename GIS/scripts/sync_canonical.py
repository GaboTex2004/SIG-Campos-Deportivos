"""Fuente canónica única de datos geográficos — SIG Deportivo UAGRM (Grupo 18).

Genera en una sola ejecución determinista:
1. Fuente canónica unificada en `GIS/data/canonical/`:
   - `canonical_dataset.json`        (manifiesto único, hashes y conteos)
   - `canonical_facilities.geojson`  (30 instalaciones únicas conciliadas)
   - `canonical_origin_records.geojson` (41 registros de origen trazables para vista auditoría/OSM/dig.)
   - `canonical_osm_only.geojson`    (25 polígonos únicos 100% OpenStreetMap ODbL)
   - `canonical_boundaries.geojson`  (3 límites universitarios referenciales OSM)
2. Exportaciones ArcGIS (GeoJSON, CSV, Shapefile completo .shp/.shx/.dbf/.prj/.cpg y ZIP)
   separadas por capa desde EXACTAMENTE los mismos registros canónicos:
   - `GIS/cartography/preliminar/` (áreas, edificios, límites universitarios, variante solo OSM y ZIPs)
   - `GIS/cartography/tabla_campos_deportivos/` + copia sincronizada en `Frontend/public/data/`
   - (Cuando existan instalaciones confirmadas y se use `--dataset confirmado`, invoca `export_data.py`
     hacia `GIS/cartography/exports/`.)
3. Verificación automática con GeoPandas de todos los Shapefiles exportados y generación del
   informe de consistencia Web vs. ArcGIS.

Uso (comando único en Docker):
    docker compose run --rm gis python scripts/sync_canonical.py
    docker compose run --rm gis python scripts/sync_canonical.py --dataset osm
    docker compose run --rm gis python scripts/sync_canonical.py --dataset confirmado
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from common import (
    BOUNDARIES_RAW,
    DEFAULT_METRIC_EPSG,
    DIGITIZED_DIR,
    PROCESSED_DIR,
    QGIS_WORK_DIR,
    RAW,
    REVIEW_DIR,
    REVIEW_MANIFEST,
    ROOT,
    VALLECITO_RAW,
    digest,
    load_review_manifest,
    preliminary_area_m2,
    read,
    write,
)

REPO_ROOT = ROOT.parent
CANONICAL_DIR = ROOT / "data/canonical"
TABLA_DIR = ROOT / "cartography/tabla_campos_deportivos"
PRELIM_DIR = ROOT / "cartography/preliminar"
EXPORTS_DIR = ROOT / "cartography/exports"

VALID_OSM_ID_RE = re.compile(r"^(node|way|relation)/[0-9]+$")

SEDE_NAMES = {
    "CAMPUS": "Campus Universitario",
    "CU": "Ciudadela Universitaria UAGRM",
    "VALLECITO": "UAGRM El Vallecito",
    "MUSEO": "Museo de Historia Natural",
}

BOUNDARY_TO_SEDE = {
    "Campus Universitario Universidad Autónoma Gabriel René Moreno": "CAMPUS",
    "Ciudadela Universitaria UAGRM": "CU",
    "UAGRM El Vallecito": "VALLECITO",
}

SPORT_LABELS_ES = {
    "soccer": "Fútbol",
    "futsal": "Fútbol de salón",
    "basketball": "Básquet",
    "volleyball": "Voleibol",
    "multi": "Multideportivo",
    "tennis": "Tenis",
    "padel": "Pádel",
    "running": "Atletismo",
    "fitness": "Ejercicio",
    "racquet": "Raquetbol",
    "swimming_pool": "Natación",
}

MATERIAL_LABELS_ES = {
    "grass": "Césped natural",
    "cesped_natural": "Césped natural",
    "artificial_turf": "Césped sintético",
    "cesped_sintetico": "Césped sintético",
    "concrete": "Cemento",
    "cemento": "Cemento",
    "asphalt": "Pavimento",
    "pavimento": "Pavimento",
    "dirt": "Tierra",
    "tierra": "Tierra",
    "gravel": "Ripio",
    "ripio": "Ripio",
}

MANUAL_TYPE_INFO = {
    "CANCHA_FUTBOL": ("CANCHA", "Cancha deportiva", "CANCHA_FUTBOL", "Cancha de fútbol"),
    "CANCHA_MULTIPLE": ("CANCHA", "Cancha deportiva", "CANCHA_MULTIPLE", "Cancha múltiple"),
    "ESTADIO": ("ESTADIO", "Estadio", "ESTADIO", "Estadio"),
    "CENTRO_DEPORTIVO": ("CENTRO_DEPORTIVO", "Centro deportivo", "CENTRO_DEPORTIVO", "Centro deportivo"),
    "ESTACION_FITNESS": ("ESTACION_FITNESS", "Estación de ejercicio", "ESTACION_FITNESS", "Estación de ejercicio"),
    "PISTA_ATLETISMO": ("PISTA", "Pista deportiva", "PISTA_ATLETISMO", "Pista de atletismo"),
    "PISTA": ("PISTA", "Pista deportiva", "PISTA", "Pista deportiva"),
    "PISCINA": ("PISCINA", "Piscina", "PISCINA", "Piscina"),
    "EDIFICIO_DEPORTIVO": ("EDIFICIO_DEPORTIVO", "Edificio deportivo", "EDIFICIO_DEPORTIVO", "Edificio deportivo"),
}

CATEGORY_BY_LEISURE = {
    "pitch": ("CANCHA", "Cancha deportiva"),
    "swimming_pool": ("PISCINA", "Piscina"),
    "stadium": ("ESTADIO", "Estadio"),
    "sports_centre": ("CENTRO_DEPORTIVO", "Centro deportivo"),
    "track": ("PISTA", "Pista deportiva"),
    "fitness_station": ("ESTACION_FITNESS", "Estación de ejercicio"),
}

# Todas las columnas DBF <= 10 caracteres para compatibilidad estricta con ArcMap 10.8 / ArcGIS Pro
COMBINED_DBF_COLUMNS = [
    "CODIGO",
    "NOMBRE",
    "CAPA",
    "TIPO",
    "DEPORTE",
    "MATERIAL",
    "SEDE",
    "SEDE_NOM",
    "AREA_M2",
    "FUENTE",
    "OSM_ID",
    "ESTADO",
    "REL_ESP",
]

LAYER_DBF_COLUMNS = {
    "area": [
        "CODIGO",
        "TIPO",
        "NOMBRE",
        "SEDE",
        "SEDE_NOM",
        "DEPORTE",
        "MATERIAL",
        "AREA_M2",
        "FUENTE",
        "OSM_ID",
        "ESTADO",
        "REL_ESP",
        "GRUPO",
    ],
    "edificio": [
        "CODIGO",
        "NOMBRE",
        "SEDE",
        "SEDE_NOM",
        "USO",
        "DEPORTE",
        "AREA_M2",
        "FUENTE",
        "OSM_ID",
        "ESTADO",
        "GRUPO",
    ],
    "limites_universitarios": [
        "CODIGO",
        "NOMBRE",
        "SEDE",
        "OFICIAL",
        "ESTADO",
        "AREA_M2",
        "FUENTE",
        "OSM_ID",
        "GRUPO",
    ],
}

RECONCILED_INVENTORY_COLUMNS = [
    "CODIGO",
    "NOMBRE",
    "CAPA",
    "TIPO",
    "TIPO_NOM",
    "DEPORTE",
    "MATERIAL",
    "SEDE",
    "SEDE_NOM",
    "REL_ESP",
    "DIST_M",
    "AREA_M2",
    "AREA_UTM20",
    "FUENTE",
    "SURVEY_ID",
    "OSM_IDS",
    "GEO_SEL",
    "MOTIVO_GEO",
    "ESTADO",
    "REVISION",
    "VERIFICADO",
    "GRUPO",
]


def _geodesic_area_m2(geom_dict: dict) -> float | None:
    """Superficie geodésica reproducible WGS 84 (m²), equivalente a ST_Area(geom::geography)."""
    if not isinstance(geom_dict, dict) or geom_dict.get("type") not in {"Polygon", "MultiPolygon"}:
        return None
    from pyproj import Geod
    from shapely.geometry import shape

    geod = Geod(ellps="WGS84")
    area, _ = geod.geometry_area_perimeter(shape(geom_dict))
    return round(abs(float(area)), 2)


def _to_multipolygon(geom_dict: dict) -> dict:
    gtype = geom_dict.get("type")
    if gtype == "MultiPolygon":
        return geom_dict
    if gtype == "Polygon":
        return {"type": "MultiPolygon", "coordinates": [geom_dict["coordinates"]]}
    return geom_dict


def _feature_bbox(geom_dict: dict) -> list[float] | None:
    from shapely.geometry import shape

    bounds = shape(geom_dict).bounds
    if len(bounds) != 4:
        return None
    return [round(float(v), 6) for v in bounds]


def _is_valid_osm_id(val: str | None) -> bool:
    return isinstance(val, str) and bool(VALID_OSM_ID_RE.fullmatch(val.strip()))


def _parse_sports(sport_raw: str | None) -> list[str]:
    if not sport_raw:
        return []
    out: list[str] = []
    for part in str(sport_raw).split(";"):
        s = part.strip().lower()
        if s and s not in out:
            out.append(s)
    return out


def _format_sports_es(sports: list[str], categoria: str | None = None) -> str:
    if sports:
        return ", ".join(SPORT_LABELS_ES.get(s, s) for s in sports)
    if categoria == "PISCINA":
        return "Natación"
    return ""


def _osm_descriptive_name(
    leisure: str | None,
    sports: list[str],
    registered_name: str | None,
    spatial_rel: str | None,
    sede_code: str,
    idx: int,
) -> str:
    if registered_name:
        return str(registered_name).strip()
    is_inside = spatial_rel == "contenido"
    sede_label = SEDE_NAMES.get(sede_code, sede_code)
    short_sede = {"CAMPUS": "CAMPUS", "CU": "CU", "VALLECITO": "VAL"}.get(sede_code, sede_code)
    if leisure == "swimming_pool":
        return f"Piscina aledaña {idx} ({short_sede}) — candidato OSM"
    if leisure == "sports_centre":
        return f"Centro deportivo — {sede_label} (candidato OSM)" if is_inside else f"Centro deportivo aledaño {idx} ({short_sede}) — candidato OSM"
    if leisure == "stadium":
        return f"Estadio — {sede_label} (candidato OSM)"
    if leisure == "track":
        return f"Pista deportiva — {sede_label} (candidato OSM)"
    if leisure == "pitch":
        if sports == ["soccer"]:
            base = "Cancha de fútbol"
        elif len(sports) > 1 or sports == ["multi"]:
            base = "Cancha polifuncional"
        elif len(sports) == 1:
            base = f"Cancha de {SPORT_LABELS_ES.get(sports[0], sports[0]).lower()}"
        else:
            base = "Cancha deportiva"
        return (
            f"{base} — {sede_label} (candidato OSM)"
            if is_inside
            else f"{base} aledaña {idx} ({short_sede}) — candidato OSM"
        )
    return f"Instalación deportiva aledaña {idx} ({short_sede}) — candidato OSM"


def _osm_type_code(leisure: str | None, sports: list[str]) -> tuple[str, str, str, str]:
    if leisure == "swimming_pool":
        return ("PISCINA", "Piscina", "PISCINA", "Piscina")
    if leisure == "sports_centre":
        return ("CENTRO_DEPORTIVO", "Centro deportivo", "CENTRO_DEPORTIVO", "Centro deportivo")
    if leisure == "stadium":
        return ("ESTADIO", "Estadio", "ESTADIO", "Estadio")
    if leisure == "track":
        return ("PISTA", "Pista deportiva", "PISTA_ATLETISMO", "Pista de atletismo")
    if leisure == "fitness_station":
        return ("ESTACION_FITNESS", "Estación de ejercicio", "ESTACION_FITNESS", "Estación de ejercicio")
    if sports == ["soccer"]:
        return ("CANCHA", "Cancha deportiva", "CANCHA_FUTBOL", "Cancha de fútbol")
    if len(sports) > 1 or "multi" in sports:
        return ("CANCHA", "Cancha deportiva", "CANCHA_MULTIPLE", "Cancha múltiple")
    if leisure == "pitch":
        return ("CANCHA", "Cancha deportiva", "CANCHA_MULTIPLE", "Cancha deportiva")
    return ("OTRO_DEPORTIVO", "Instalación deportiva", "OTRO_AREA", "Instalación deportiva")


def _manual_type_info(entity_type: str, tipo_raw: str | None) -> tuple[str, str, str, str]:
    if entity_type == "edificio":
        return MANUAL_TYPE_INFO["EDIFICIO_DEPORTIVO"]
    if tipo_raw and tipo_raw in MANUAL_TYPE_INFO:
        return MANUAL_TYPE_INFO[tipo_raw]
    if entity_type == "punto_interes":
        return ("PUNTO_INTERES", "Acceso / Punto de interés", tipo_raw or "ENTRADA", "Acceso / Punto de interés")
    if entity_type == "via":
        return ("VIA", "Sendero / Vía", tipo_raw or "SENDERO", "Sendero / Vía")
    return ("CANCHA", "Cancha deportiva", tipo_raw or "CANCHA_MULTIPLE", "Cancha deportiva")


def _load_digitized_osm_matches() -> dict[str, str]:
    csv_path = DIGITIZED_DIR / "campus_modulos_15_resumen.csv"
    if not csv_path.exists():
        return {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        return {
            row["codigo"].strip(): row["osm_match"].strip()
            for row in csv.DictReader(fh)
            if row.get("codigo") and row.get("osm_match")
        }


def build_canonical_bundle(
    *,
    manifest_path: Path = REVIEW_MANIFEST,
    spatial_candidates_path: Path = QGIS_WORK_DIR / "spatial_candidates_work.geojson",
    reconciliation_path: Path = DIGITIZED_DIR / "osm_reconciliation_report.json",
    boundaries_path: Path = BOUNDARIES_RAW,
) -> dict:
    """Construye en memoria la fuente canónica única (instalaciones + origen + OSM-only + límites)."""
    manifest = load_review_manifest(manifest_path)
    reviews = manifest.get("reviews", {})
    spatial_fc = read(spatial_candidates_path) if spatial_candidates_path.exists() else {"features": []}
    osm_by_id = {f["properties"]["osm_id"]: f for f in spatial_fc.get("features", [])}
    rec_report = read(reconciliation_path) if reconciliation_path.exists() else {"records": []}
    rec_by_code = {r["codigo"]: r for r in rec_report.get("records", []) if r.get("codigo")}
    declared_matches = _load_digitized_osm_matches()

    # 1) Límites universitarios canónicos (actualmente referenciales OSM; OFICIAL='N')
    boundaries_fc = read(boundaries_path) if boundaries_path.exists() else {"features": []}
    canonical_boundaries: list[dict] = []
    for idx, feat in enumerate(boundaries_fc.get("features", [])):
        p = feat.get("properties", {})
        osm_id = str(feat.get("id") or p.get("@id") or f"boundary/{idx}")
        name = str(p.get("name") or p.get("nombre") or osm_id)
        sede_code = BOUNDARY_TO_SEDE.get(name) or f"LIMITE-{idx + 1}"
        geom_mp = _to_multipolygon(feat["geometry"])
        area_geod = _geodesic_area_m2(geom_mp)
        canonical_boundaries.append(
            {
                "type": "Feature",
                "id": osm_id,
                "geometry": geom_mp,
                "properties": {
                    "layer": "limite_candidato",
                    "estado_verificacion": "candidato_no_oficial",
                    "es_oficial": False,
                    "oficial_sn": "N",
                    "estado_arcgis": "REF_OSM",
                    "es_nombre_oficial": False,
                    "codigo": sede_code,
                    "osm_id": osm_id if _is_valid_osm_id(osm_id) else None,
                    "osm_url": f"https://www.openstreetmap.org/{osm_id}" if _is_valid_osm_id(osm_id) else None,
                    "geom_type": "MultiPolygon",
                    "nombre": name,
                    "nombre_registrado": name,
                    "sede": sede_code,
                    "sede_nombre": SEDE_NAMES.get(sede_code, name),
                    "categoria": "LIMITE_CANDIDATO",
                    "categoria_nombre": "Límite universitario referencial (OSM)",
                    "tipo": "LIMITE_CANDIDATO",
                    "tipo_nombre": "Límite universitario referencial (OSM)",
                    "color": "#6D28D9",
                    "area_m2": area_geod,
                    "area_m2_preliminar": area_geod,
                    "area_metodo": "WGS84 Geod (referencial)",
                    "bbox": _feature_bbox(geom_mp),
                    "origen_datos": "osm",
                    "origen_datos_nombre": "OpenStreetMap (Overpass API · ODbL)",
                    "fuente_codigo": "OSM_ODBL",
                    "procedencia": "OpenStreetMap (ODbL) — límite universitario referencial (NO oficial)",
                    "grupo_id": 18,
                },
            }
        )

    # 2) Vínculos de reconciliación manual <-> OSM
    manual_to_osm: dict[str, list[str]] = {}
    osm_to_manual: dict[str, str] = {}
    manual_rel: dict[str, str] = {}

    for rec_id, entry in reviews.items():
        if entry.get("source_type") != "manual_survey" and not rec_id.startswith("survey/"):
            continue
        code = str(entry.get("codigo") or rec_id.removeprefix("survey/"))
        refs: list[str] = []
        rec = rec_by_code.get(code, {})
        best = rec.get("best_match") or {}
        if best.get("relationship"):
            manual_rel[code] = str(best["relationship"])
        for cand in (
            declared_matches.get(code),
            entry.get("osm_origin"),
            best.get("osm_id") if best.get("relationship") in {"coincide", "solapa_principal"} else None,
        ):
            if _is_valid_osm_id(cand) and cand not in refs:
                refs.append(cand.strip())
        refs.sort()
        manual_to_osm[code] = refs
        for oid in refs:
            osm_to_manual[oid] = code

    canonical_facilities: list[dict] = []  # 30 únicas conciliadas
    canonical_origin_records: list[dict] = []  # 41 registros de origen
    reconciled_inventory_rows: list[dict] = []

    # 3) Registros digitalizados manualmente (15)
    for rec_id, entry in reviews.items():
        if entry.get("source_type") != "manual_survey" and not rec_id.startswith("survey/"):
            continue
        if entry.get("status") == "descartado":
            continue
        geom = entry.get("geometry")
        if not geom:
            continue

        codigo = str(entry.get("codigo") or rec_id.removeprefix("survey/"))
        entity_type = str(entry.get("entity_type") or "area")
        status = str(entry.get("status") or "pendiente")
        is_confirmed = status == "confirmado" and bool(entry.get("evidence")) and bool(entry.get("verified_at"))
        effective_status = "confirmado" if is_confirmed else "pendiente"

        geom_norm = _to_multipolygon(geom) if entity_type in {"area", "edificio"} else geom
        area_geod = _geodesic_area_m2(geom_norm)
        area_utm = preliminary_area_m2(geom_norm, DEFAULT_METRIC_EPSG)

        sede_code = str(entry.get("sede") or "")
        sede_nombre = SEDE_NAMES.get(sede_code, sede_code)
        cat_code, cat_label, tipo_code, tipo_label = _manual_type_info(entity_type, entry.get("tipo"))
        sports = [str(s).strip().lower() for s in (entry.get("sports") or []) if str(s).strip()]
        deporte_texto = _format_sports_es(sports, cat_code)

        osm_refs = manual_to_osm.get(codigo, [])
        primary_osm_props = (osm_by_id.get(osm_refs[0]) or {}).get("properties", {}) if osm_refs else {}
        material_code = entry.get("material") or primary_osm_props.get("surface") or None
        material_label = MATERIAL_LABELS_ES.get(str(material_code).lower(), material_code) if material_code else ""

        nombre = str(entry.get("nombre") or codigo).strip()
        fuentes_rel = [rec_id, *osm_refs]
        osm_ids_joined = ";".join(osm_refs)
        rel_kind = manual_rel.get(codigo)

        if codigo == "CAMPUS-POLI01":
            concil_estado = "conflicto_osm_municipal"
            revision_flag = "conflicto_osm_municipal_verificar"
            alerta = (
                "Conflicto con OSM way/310141580 ('Cancha Municipal', operator=gobierno); "
                "requiere evidencia institucional antes de confirmar"
            )
        elif codigo == "CU-CANCHA06" and primary_osm_props.get("surface") == "concrete":
            concil_estado = "conciliado_osm_coincide"
            revision_flag = "revisar_superficie_osm_cemento_vs_sintetica"
            alerta = "Revisar superficie en campo: OSM indica cemento vs. KML césped sintético"
        elif len(osm_refs) >= 2:
            concil_estado = "conciliado_multipunto_osm"
            revision_flag = "consolidado_3_fuentes_pendiente_evidencia"
            alerta = "Consolida punto y polígono OSM en un solo registro sin duplicar superficie"
        elif len(osm_refs) == 1:
            concil_estado = f"conciliado_osm_{rel_kind or 'coincide'}"
            revision_flag = "pendiente_evidencia_uagrm"
            alerta = None
        else:
            concil_estado = "solo_digitalizacion"
            revision_flag = "sin_equivalente_osm_verificar_en_campo"
            alerta = "Sin polígono equivalente en OSM; verificar en campo con evidencia"

        if len(osm_refs) >= 2:
            motivo_geo = (
                f"Geometría poligonal digitalizada ({rec_id}) conciliada con "
                f"{', '.join(osm_refs)} en un único código ({codigo}); superficies no sumadas."
            )
        elif len(osm_refs) == 1:
            motivo_geo = (
                f"Geometría digitalizada ({rec_id}) asociada referencialmente a "
                f"OSM {osm_refs[0]} ({rel_kind or 'coincide'}); se conserva un solo registro."
            )
        else:
            motivo_geo = f"Geometría digitalizada manualmente ({rec_id}) sin equivalente poligonal en OSM."

        feat_props = {
            "layer": entity_type if is_confirmed else "candidato_pendiente",
            "entity_type": entity_type,
            "estado_verificacion": effective_status,
            "es_nombre_oficial": is_confirmed,
            "codigo": codigo,
            "record_id": rec_id,
            "osm_id": None,
            "osm_url": None,
            "osm_refs": osm_refs,
            "fuentes_relacionadas": fuentes_rel,
            "origen_datos": "digitalizacion_manual",
            "origen_datos_nombre": "Digitalización manual (Google Earth Pro)",
            "fuente_codigo": "DIG_MANUAL",
            "reconciliado_unico": True,
            "conciliacion_codigo": codigo,
            "conciliacion_estado": concil_estado,
            "conciliacion_motivo": motivo_geo,
            "alerta_revision": alerta,
            "revision_flag": revision_flag,
            "geom_type": geom_norm["type"],
            "nombre": nombre,
            "nombre_registrado": nombre,
            "sede": sede_code,
            "sede_nombre": sede_nombre,
            "categoria": cat_code,
            "categoria_nombre": cat_label,
            "tipo": tipo_code,
            "tipo_nombre": tipo_label,
            "sports": sports,
            "sports_es": [SPORT_LABELS_ES.get(s, s).lower() for s in sports],
            "deporte_texto": deporte_texto,
            "color": "#1A7F37" if is_confirmed and entity_type == "area" else "#1D4ED8" if is_confirmed and entity_type == "edificio" else "#C2410C",
            "leisure": None,
            "sport": ";".join(sports) if sports else None,
            "building": "yes" if entity_type == "edificio" else None,
            "material": material_code,
            "material_nombre": material_label or None,
            "superficie": material_code,
            "acceso": entry.get("acceso"),
            "uso": entry.get("uso") or ("deportivo" if entity_type == "edificio" else None),
            "nota": entry.get("notes"),
            "operator": None,
            "source": "Google Earth Pro (digitalización Grupo 18)",
            "source_file": entry.get("geometry_file"),
            "area_m2": area_geod if is_confirmed else None,
            "area_m2_preliminar": area_geod,
            "area_m2_utm20s": area_utm,
            "area_metodo": "WGS84 Geod",
            "spatial_rel": "digitalizacion_manual",
            "distance_m": 0.0,
            "boundary_ref": sede_nombre,
            "evidencia": entry.get("evidence"),
            "verificado_en": entry.get("verified_at"),
            "procedencia": (
                "Digitalización manual Grupo 18 (Google Earth Pro) — "
                "pendiente de verificación de campo y revisión de redistribución"
                if not is_confirmed
                else "Levantamiento verificado Grupo 18"
            ),
            "grupo_id": int(entry.get("grupo_id", 18)),
        }
        feat_obj = {
            "type": "Feature",
            "id": rec_id,
            "geometry": geom_norm,
            "properties": feat_props,
        }
        canonical_facilities.append(feat_obj)
        canonical_origin_records.append(feat_obj)
        reconciled_inventory_rows.append(
            {
                "CODIGO": codigo,
                "NOMBRE": nombre,
                "CAPA": entity_type,
                "TIPO": tipo_code,
                "TIPO_NOM": tipo_label,
                "DEPORTE": deporte_texto,
                "MATERIAL": material_label,
                "SEDE": sede_code,
                "SEDE_NOM": sede_nombre,
                "REL_ESP": "digitalizacion_manual",
                "DIST_M": 0.0,
                "AREA_M2": area_geod,
                "AREA_UTM20": area_utm,
                "FUENTE": "DIG_MANUAL",
                "SURVEY_ID": rec_id,
                "OSM_IDS": osm_ids_joined,
                "GEO_SEL": "digitalizacion_manual_google_earth",
                "MOTIVO_GEO": motivo_geo,
                "ESTADO": effective_status,
                "REVISION": revision_flag,
                "VERIFICADO": entry.get("verified_at") or "",
                "GRUPO": int(entry.get("grupo_id", 18)),
            }
        )

    # 4) Candidatos espaciales OSM (26 registros de origen: 15 únicos adicionales + 11 solapados)
    used_codes = {f["properties"]["codigo"] for f in canonical_facilities}
    seq_by_group: dict[str, int] = {}

    for feat in spatial_fc.get("features", []):
        p = feat.get("properties", {})
        osm_id = str(p.get("osm_id") or feat.get("id") or "")
        if not _is_valid_osm_id(osm_id):
            continue
        rev = reviews.get(osm_id, {})
        if rev.get("status") == "descartado":
            continue

        geom = feat["geometry"]
        gtype = geom["type"]
        entity_type = "punto_interes" if gtype == "Point" else "via" if gtype == "LineString" else "area"
        geom_norm = _to_multipolygon(geom) if entity_type == "area" else geom
        area_geod = _geodesic_area_m2(geom_norm)
        area_utm = preliminary_area_m2(geom_norm, DEFAULT_METRIC_EPSG)

        boundary_ref = p.get("boundary_ref") or ""
        sede_code = rev.get("sede") or BOUNDARY_TO_SEDE.get(boundary_ref, "EXT")
        sede_nombre = SEDE_NAMES.get(sede_code, boundary_ref or sede_code)
        leisure = p.get("leisure")
        sports = _parse_sports(p.get("sport"))
        cat_code, cat_label, tipo_code, tipo_label = _osm_type_code(leisure, sports)
        deporte_texto = _format_sports_es(sports, cat_code)
        material_code = p.get("surface") or None
        material_label = MATERIAL_LABELS_ES.get(str(material_code).lower(), material_code) if material_code else ""
        spatial_rel = p.get("spatial_rel") or "cercano"
        dist_m = p.get("distance_m")
        registered_name = rev.get("nombre") or p.get("name") or None

        matched_manual_code = osm_to_manual.get(osm_id)
        if matched_manual_code:
            # Registro de origen OSM que solapa una instalación digitalizada (se conserva íntegro en vista OSM/origen)
            display_name = (
                registered_name
                or f"{tipo_label} — {sede_nombre} (candidato OSM)"
            )
            feat_obj = {
                "type": "Feature",
                "id": osm_id,
                "geometry": geom_norm,
                "properties": {
                    "layer": "candidato_pendiente",
                    "entity_type": entity_type,
                    "estado_verificacion": "pendiente",
                    "es_nombre_oficial": False,
                    "codigo": osm_id,
                    "record_id": osm_id,
                    "osm_id": osm_id,
                    "osm_url": f"https://www.openstreetmap.org/{osm_id}",
                    "osm_refs": [osm_id],
                    "fuentes_relacionadas": [osm_id, f"survey/{matched_manual_code}"],
                    "origen_datos": "osm",
                    "origen_datos_nombre": "OpenStreetMap (Overpass API · ODbL)",
                    "fuente_codigo": "OSM_ODBL",
                    "reconciliado_unico": False,
                    "conciliacion_codigo": matched_manual_code,
                    "conciliacion_estado": "solapado_por_digitalizacion",
                    "conciliacion_motivo": (
                        f"Coincide espacialmente con {matched_manual_code} (survey/{matched_manual_code}); "
                        "conservado íntegro en vista OSM sin duplicarlo en el inventario conciliado."
                    ),
                    "alerta_revision": f"Representa el mismo espacio que {matched_manual_code} (no duplicar superficie)",
                    "revision_flag": "solapado_por_digitalizacion",
                    "geom_type": geom_norm["type"],
                    "nombre": display_name,
                    "nombre_registrado": registered_name,
                    "sede": sede_code,
                    "sede_nombre": sede_nombre,
                    "categoria": cat_code,
                    "categoria_nombre": cat_label,
                    "tipo": tipo_code,
                    "tipo_nombre": tipo_label,
                    "sports": sports,
                    "sports_es": [SPORT_LABELS_ES.get(s, s).lower() for s in sports],
                    "deporte_texto": deporte_texto,
                    "color": "#D97706",
                    "leisure": leisure,
                    "sport": ";".join(sports) if sports else p.get("sport"),
                    "building": p.get("building"),
                    "material": material_code,
                    "material_nombre": material_label or None,
                    "superficie": material_code,
                    "acceso": p.get("access"),
                    "uso": None,
                    "nota": None,
                    "operator": p.get("operator"),
                    "source": p.get("source") or "OpenStreetMap (Overpass API)",
                    "source_file": p.get("source_file"),
                    "area_m2": None,
                    "area_m2_preliminar": area_geod,
                    "area_m2_utm20s": area_utm,
                    "area_metodo": "WGS84 Geod" if area_geod is not None else None,
                    "spatial_rel": spatial_rel,
                    "distance_m": dist_m,
                    "boundary_ref": boundary_ref,
                    "evidencia": None,
                    "verificado_en": None,
                    "procedencia": "OpenStreetMap (ODbL) — candidato espacial sin verificar (NO oficial)",
                    "grupo_id": 18,
                },
            }
            canonical_origin_records.append(feat_obj)
            continue

        # Registro OSM único adicional (15 polígonos: 9 CU aledaños, 1 Campus aledaño, 5 Vallecito)
        if gtype not in {"Polygon", "MultiPolygon"}:
            continue

        short_prefix = {"CAMPUS": "CAMPUS", "CU": "CU", "VALLECITO": "VAL"}.get(sede_code, "EXT")
        short_cat = {
            "PISCINA": "PISC",
            "CENTRO_DEPORTIVO": "POLI",
            "PISTA": "PISTA",
        }.get(cat_code, "CANCHA")
        is_inside = spatial_rel == "contenido"
        code_suffix = short_cat if (is_inside or short_cat == "PISC") else f"EXT-{short_cat}"
        group_key = f"{short_prefix}-{code_suffix}"
        seq_by_group[group_key] = seq_by_group.get(group_key, 0) + 1
        idx = seq_by_group[group_key]
        codigo = f"{group_key}{idx:02d}"
        while codigo in used_codes:
            idx += 1
            seq_by_group[group_key] = idx
            codigo = f"{group_key}{idx:02d}"
        used_codes.add(codigo)

        display_name = _osm_descriptive_name(
            leisure, sports, registered_name, spatial_rel, sede_code, idx
        )

        if leisure == "swimming_pool" and spatial_rel == "cercano":
            concil_estado = "probable_privada_externa"
            revision_flag = "probable_piscina_residencial_externa"
            alerta = "Piscina aledaña fuera del recinto; verificar si es residencial privada (no UAGRM)"
            motivo_geo = f"Polígono OSM ({osm_id}) externo al límite candidato; probable piscina residencial privada."
        elif spatial_rel == "cercano":
            concil_estado = "verificar_pertenencia_aledana"
            revision_flag = "aledana_fuera_de_limite_verificar_pertenencia"
            alerta = "Zona aledaña fuera del límite candidato; la cercanía no prueba pertenencia UAGRM"
            motivo_geo = f"Polígono OSM ({osm_id}) a {dist_m} m del límite candidato; verificar pertenencia."
        elif sede_code == "VALLECITO":
            concil_estado = "pendiente_vallecito"
            revision_flag = "vallecito_diferido_pendiente_verificacion"
            alerta = "Sede El Vallecito pendiente de verificación de campo"
            motivo_geo = f"Polígono OSM ({osm_id}) dentro de El Vallecito (sede diferida pendiente de evidencia)."
        else:
            concil_estado = "pendiente_revision_osm"
            revision_flag = "pendiente_evidencia_uagrm"
            alerta = None
            motivo_geo = f"Polígono OSM ({osm_id}) sin digitalización manual equivalente; pendiente de evidencia."

        feat_obj = {
            "type": "Feature",
            "id": osm_id,
            "geometry": geom_norm,
            "properties": {
                "layer": "candidato_pendiente",
                "entity_type": "area",
                "estado_verificacion": "pendiente",
                "es_nombre_oficial": False,
                "codigo": codigo,
                "record_id": osm_id,
                "osm_id": osm_id,
                "osm_url": f"https://www.openstreetmap.org/{osm_id}",
                "osm_refs": [osm_id],
                "fuentes_relacionadas": [osm_id],
                "origen_datos": "osm",
                "origen_datos_nombre": "OpenStreetMap (Overpass API · ODbL)",
                "fuente_codigo": "OSM_ODBL",
                "reconciliado_unico": True,
                "conciliacion_codigo": codigo,
                "conciliacion_estado": concil_estado,
                "conciliacion_motivo": motivo_geo,
                "alerta_revision": alerta,
                "revision_flag": revision_flag,
                "geom_type": geom_norm["type"],
                "nombre": display_name,
                "nombre_registrado": registered_name,
                "sede": sede_code,
                "sede_nombre": sede_nombre,
                "categoria": cat_code,
                "categoria_nombre": cat_label,
                "tipo": tipo_code,
                "tipo_nombre": tipo_label,
                "sports": sports,
                "sports_es": [SPORT_LABELS_ES.get(s, s).lower() for s in sports],
                "deporte_texto": deporte_texto,
                "color": "#D97706",
                "leisure": leisure,
                "sport": ";".join(sports) if sports else p.get("sport"),
                "building": p.get("building"),
                "material": material_code,
                "material_nombre": material_label or None,
                "superficie": material_code,
                "acceso": p.get("access"),
                "uso": None,
                "nota": None,
                "operator": p.get("operator"),
                "source": p.get("source") or "OpenStreetMap (Overpass API)",
                "source_file": p.get("source_file"),
                "area_m2": None,
                "area_m2_preliminar": area_geod,
                "area_m2_utm20s": area_utm,
                "area_metodo": "WGS84 Geod",
                "spatial_rel": spatial_rel,
                "distance_m": dist_m,
                "boundary_ref": boundary_ref,
                "evidencia": None,
                "verificado_en": None,
                "procedencia": "OpenStreetMap (ODbL) — candidato espacial sin verificar (NO oficial)",
                "grupo_id": 18,
            },
        }
        canonical_facilities.append(feat_obj)
        canonical_origin_records.append(feat_obj)
        reconciled_inventory_rows.append(
            {
                "CODIGO": codigo,
                "NOMBRE": display_name,
                "CAPA": "area",
                "TIPO": tipo_code,
                "TIPO_NOM": tipo_label,
                "DEPORTE": deporte_texto,
                "MATERIAL": material_label,
                "SEDE": sede_code,
                "SEDE_NOM": sede_nombre,
                "REL_ESP": spatial_rel,
                "DIST_M": dist_m,
                "AREA_M2": area_geod,
                "AREA_UTM20": area_utm,
                "FUENTE": "OSM_ODBL",
                "SURVEY_ID": "",
                "OSM_IDS": osm_id,
                "GEO_SEL": "osm_overpass_polygon",
                "MOTIVO_GEO": motivo_geo,
                "ESTADO": "pendiente",
                "REVISION": revision_flag,
                "VERIFICADO": "",
                "GRUPO": 18,
            }
        )

    # 5) Subconjunto canónico 100% OpenStreetMap ODbL (25 polígonos únicos sin trazados Google Earth)
    osm_only_features: list[dict] = []
    osm_seq: dict[str, int] = {}
    for feat in spatial_fc.get("features", []):
        p = feat.get("properties", {})
        osm_id = str(p.get("osm_id") or feat.get("id") or "")
        if not _is_valid_osm_id(osm_id):
            continue
        geom = feat["geometry"]
        if geom["type"] not in {"Polygon", "MultiPolygon"}:
            continue
        geom_mp = _to_multipolygon(geom)
        area_geod = _geodesic_area_m2(geom_mp)
        boundary_ref = p.get("boundary_ref") or ""
        sede_code = BOUNDARY_TO_SEDE.get(boundary_ref, "EXT")
        sede_nombre = SEDE_NAMES.get(sede_code, boundary_ref or sede_code)
        leisure = p.get("leisure")
        sports = _parse_sports(p.get("sport"))
        cat_code, _, tipo_code, tipo_label = _osm_type_code(leisure, sports)
        deporte_texto = _format_sports_es(sports, cat_code)
        material_code = p.get("surface") or None
        material_label = MATERIAL_LABELS_ES.get(str(material_code).lower(), material_code) if material_code else ""
        spatial_rel = p.get("spatial_rel") or "cercano"
        short_sede = {"CAMPUS": "CAMPUS", "CU": "CU", "VALLECITO": "VAL"}.get(sede_code, "EXT")
        short_cat = {"PISCINA": "PISC", "CENTRO_DEPORTIVO": "POLI", "PISTA": "PISTA"}.get(cat_code, "CANCHA")
        key = f"OSM-{short_sede}-{short_cat}"
        osm_seq[key] = osm_seq.get(key, 0) + 1
        idx = osm_seq[key]
        code = f"{key}{idx:02d}"
        osm_ids_combined = "way/250692718;node/4062511758" if osm_id == "way/250692718" else osm_id
        nombre = (
            "Estadio Universitario (polígono OSM)"
            if osm_id == "way/250692718"
            else _osm_descriptive_name(leisure, sports, p.get("name"), spatial_rel, sede_code, idx)
        )
        osm_only_features.append(
            {
                "type": "Feature",
                "id": code,
                "geometry": geom_mp,
                "properties": {
                    "CODIGO": code,
                    "TIPO": tipo_code,
                    "NOMBRE": nombre,
                    "SEDE": sede_code,
                    "SEDE_NOM": sede_nombre,
                    "DEPORTE": deporte_texto,
                    "MATERIAL": material_label,
                    "AREA_M2": area_geod,
                    "FUENTE": "OSM_ODBL",
                    "OSM_ID": osm_ids_combined,
                    "ESTADO": "pendiente",
                    "REL_ESP": spatial_rel,
                    "GRUPO": 18,
                },
            }
        )

    confirmed_count = sum(1 for f in canonical_facilities if f["properties"]["estado_verificacion"] == "confirmado")
    manifest_summary = {
        "schema_version": 2,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "definitivo" if confirmed_count > 0 and confirmed_count == len(canonical_facilities) else "preliminar",
        "crs": "EPSG:4326",
        "area_method": "WGS84 Geod (pyproj.Geod, equivalente a PostGIS ST_Area(geom::geography))",
        "metric_reference_epsg": f"EPSG:{DEFAULT_METRIC_EPSG}",
        "source_sha256": {
            "osm_raw": digest(RAW) if RAW.exists() else None,
            "vallecito_raw": digest(VALLECITO_RAW) if VALLECITO_RAW.exists() else None,
            "boundaries_raw": digest(boundaries_path) if boundaries_path.exists() else None,
            "review_manifest": digest(manifest_path) if manifest_path.exists() else None,
        },
        "counts": {
            "unique_reconciled": len(canonical_facilities),
            "origin_records": len(canonical_origin_records),
            "osm_origin_candidates": sum(1 for f in canonical_origin_records if f["properties"]["origen_datos"] == "osm"),
            "manual_digitized": sum(1 for f in canonical_origin_records if f["properties"]["origen_datos"] == "digitalizacion_manual"),
            "osm_only_unique_polygons": len(osm_only_features),
            "by_layer": {
                "area": sum(1 for f in canonical_facilities if f["properties"]["entity_type"] == "area"),
                "edificio": sum(1 for f in canonical_facilities if f["properties"]["entity_type"] == "edificio"),
                "punto_interes": sum(1 for f in canonical_facilities if f["properties"]["entity_type"] == "punto_interes"),
                "via": sum(1 for f in canonical_facilities if f["properties"]["entity_type"] == "via"),
                "limites_universitarios": len(canonical_boundaries),
            },
            "by_sede": {
                "CU": sum(1 for f in canonical_facilities if f["properties"]["sede"] == "CU"),
                "CAMPUS": sum(1 for f in canonical_facilities if f["properties"]["sede"] == "CAMPUS"),
                "VALLECITO": sum(1 for f in canonical_facilities if f["properties"]["sede"] == "VALLECITO"),
            },
            "confirmed": confirmed_count,
            "pending": len(canonical_facilities) - confirmed_count,
            "discarded": sum(1 for e in reviews.values() if e.get("status") == "descartado"),
        },
    }

    return {
        "manifest": manifest_summary,
        "facilities": canonical_facilities,
        "origin_records": canonical_origin_records,
        "osm_only": osm_only_features,
        "boundaries": canonical_boundaries,
        "inventory_rows": reconciled_inventory_rows,
    }


def _dbf_row_for_combined(feat: dict) -> dict:
    p = feat["properties"]
    return {
        "CODIGO": p["codigo"],
        "NOMBRE": p["nombre"],
        "CAPA": p["entity_type"],
        "TIPO": p["tipo"],
        "DEPORTE": p.get("deporte_texto") or "",
        "MATERIAL": p.get("material_nombre") or "",
        "SEDE": p["sede"],
        "SEDE_NOM": p.get("sede_nombre") or p["sede"],
        "AREA_M2": p.get("area_m2") if p.get("area_m2") is not None else p.get("area_m2_preliminar"),
        "FUENTE": p.get("fuente_codigo") or "OSM_ODBL",
        "OSM_ID": ";".join(p.get("osm_refs") or []) or (p.get("osm_id") or ""),
        "ESTADO": p["estado_verificacion"],
        "REL_ESP": "digitalizado" if p.get("spatial_rel") == "digitalizacion_manual" else (p.get("spatial_rel") or ""),
    }


def _dbf_row_for_layer(layer_key: str, feat: dict) -> dict:
    p = feat["properties"]
    if layer_key == "area":
        return {
            "CODIGO": p["codigo"],
            "TIPO": p["tipo"],
            "NOMBRE": p["nombre"],
            "SEDE": p["sede"],
            "SEDE_NOM": p.get("sede_nombre") or p["sede"],
            "DEPORTE": p.get("deporte_texto") or "",
            "MATERIAL": p.get("material_nombre") or "",
            "AREA_M2": p.get("area_m2") if p.get("area_m2") is not None else p.get("area_m2_preliminar"),
            "FUENTE": p.get("fuente_codigo") or "OSM_ODBL",
            "OSM_ID": ";".join(p.get("osm_refs") or []) or (p.get("osm_id") or ""),
            "ESTADO": p["estado_verificacion"],
            "REL_ESP": "digitalizado" if p.get("spatial_rel") == "digitalizacion_manual" else (p.get("spatial_rel") or ""),
            "GRUPO": p.get("grupo_id", 18),
        }
    if layer_key == "edificio":
        return {
            "CODIGO": p["codigo"],
            "NOMBRE": p["nombre"],
            "SEDE": p["sede"],
            "SEDE_NOM": p.get("sede_nombre") or p["sede"],
            "USO": p.get("uso") or "deportivo",
            "DEPORTE": p.get("deporte_texto") or "",
            "AREA_M2": p.get("area_m2") if p.get("area_m2") is not None else p.get("area_m2_preliminar"),
            "FUENTE": p.get("fuente_codigo") or "DIG_MANUAL",
            "OSM_ID": ";".join(p.get("osm_refs") or []) or (p.get("osm_id") or ""),
            "ESTADO": p["estado_verificacion"],
            "GRUPO": p.get("grupo_id", 18),
        }
    if layer_key == "limites_universitarios":
        return {
            "CODIGO": p["codigo"],
            "NOMBRE": p["nombre"],
            "SEDE": p["sede"],
            "OFICIAL": p.get("oficial_sn", "N"),
            "ESTADO": p.get("estado_arcgis", "REF_OSM"),
            "AREA_M2": p.get("area_m2_preliminar"),
            "FUENTE": p.get("fuente_codigo", "OSM_ODBL"),
            "OSM_ID": p.get("osm_id") or "",
            "GRUPO": p.get("grupo_id", 18),
        }
    raise ValueError(f"Capa no soportada: {layer_key}")


def _write_layer_exports(
    out_dir: Path,
    stem: str,
    columns: list[str],
    rows: list[dict],
    geometries: list[dict],
    status_tag: str,
) -> list[str]:
    import geopandas as gpd
    from shapely.geometry import shape

    if not all(len(c) <= 10 for c in columns):
        bad = [c for c in columns if len(c) > 10]
        raise ValueError(f"Columnas DBF exceden 10 caracteres en {stem}: {bad}")

    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"{stem}.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)

    gj_features = [
        {"type": "Feature", "id": row["CODIGO"], "properties": row, "geometry": geom}
        for row, geom in zip(rows, geometries)
    ]
    gj_path = out_dir / f"{stem}.geojson"
    write(
        gj_path,
        {
            "type": "FeatureCollection",
            "name": stem,
            "crs": "EPSG:4326",
            "status": status_tag,
            "features": gj_features,
        },
    )

    shp_path = out_dir / f"{stem}.shp"
    gdf = gpd.GeoDataFrame(
        rows,
        geometry=[shape(g) for g in geometries],
        crs="EPSG:4326",
    )
    gdf.to_file(shp_path, engine="pyogrio", encoding="UTF-8")

    # Verificar inmediatamente con GeoPandas que los 5 componentes y atributos sean íntegros
    for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg"):
        if not (out_dir / f"{stem}{ext}").exists():
            raise RuntimeError(f"Falta componente obligatorio {stem}{ext}")
    readback = gpd.read_file(shp_path)
    if len(readback) != len(rows):
        raise RuntimeError(f"Conteo inconsistente en {stem}.shp: {len(readback)} != {len(rows)}")
    if readback.crs is None or readback.crs.to_epsg() != 4326:
        raise RuntimeError(f"CRS inválido en {stem}.shp: {readback.crs}")
    if not bool(readback.geometry.is_valid.all()):
        raise RuntimeError(f"Geometría inválida detectada al leer {stem}.shp")

    return [f"{stem}{ext}" for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg", ".csv", ".geojson")]


def sync_all(
    *,
    dataset: str = "conciliado",
    canonical_dir: Path = CANONICAL_DIR,
    tabla_dir: Path = TABLA_DIR,
    prelim_dir: Path = PRELIM_DIR,
    review_dir: Path = REVIEW_DIR,
    sync_frontend: bool = True,
    write_docs: bool = True,
) -> dict:
    """Regenera la fuente canónica y TODAS las exportaciones ArcGIS y Web en un solo paso."""
    if dataset == "confirmado":
        from export_data import export as export_confirmed

        conf_path = PROCESSED_DIR / "transformed_confirmed.geojson"
        if not conf_path.exists():
            conf_path = PROCESSED_DIR / "confirmed.geojson"
        data = read(conf_path) if conf_path.exists() else {"features": []}
        return export_confirmed(
            data,
            EXPORTS_DIR,
            fmt="all",
            layer="all",
            boundaries_path=BOUNDARIES_RAW,
            with_zip=True,
        )

    bundle = build_canonical_bundle()
    manifest = bundle["manifest"]
    facilities = bundle["facilities"]
    origin_records = bundle["origin_records"]
    osm_only = bundle["osm_only"]
    boundaries = bundle["boundaries"]
    inventory_rows = bundle["inventory_rows"]

    # 1) Escribir fuente canónica única (leída directamente por el Backend en modo local)
    canonical_dir.mkdir(parents=True, exist_ok=True)
    write(canonical_dir / "canonical_dataset.json", manifest)
    write(
        canonical_dir / "canonical_facilities.geojson",
        {
            "type": "FeatureCollection",
            "name": "canonical_facilities",
            "crs": "EPSG:4326",
            "status": manifest["status"],
            "features": facilities,
        },
    )
    write(
        canonical_dir / "canonical_origin_records.geojson",
        {
            "type": "FeatureCollection",
            "name": "canonical_origin_records",
            "crs": "EPSG:4326",
            "status": manifest["status"],
            "features": origin_records,
        },
    )
    write(
        canonical_dir / "canonical_osm_only.geojson",
        {
            "type": "FeatureCollection",
            "name": "canonical_osm_only",
            "crs": "EPSG:4326",
            "status": manifest["status"],
            "features": osm_only,
        },
    )
    write(
        canonical_dir / "canonical_boundaries.geojson",
        {
            "type": "FeatureCollection",
            "name": "canonical_boundaries",
            "crs": "EPSG:4326",
            "status": "referencial_osm",
            "features": boundaries,
        },
    )

    # 2) Escribir inventario conciliado de revisión en GIS/data/review/
    review_dir.mkdir(parents=True, exist_ok=True)
    with (review_dir / "inventario_trabajo_conciliado.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=RECONCILED_INVENTORY_COLUMNS)
        w.writeheader()
        w.writerows(inventory_rows)
    write(
        review_dir / "inventario_trabajo_conciliado.geojson",
        {
            "type": "FeatureCollection",
            "name": "inventario_trabajo_conciliado",
            "crs": "EPSG:4326",
            "status": "PRELIMINAR_NO_CONFIRMADO",
            "features": [
                {"type": "Feature", "id": row["CODIGO"], "properties": row, "geometry": feat["geometry"]}
                for row, feat in zip(inventory_rows, facilities)
            ],
        },
    )
    write(review_dir / "inventario_trabajo_conciliado.json", manifest)
    write(
        review_dir / "inventario_trabajo_osm_only.geojson",
        {
            "type": "FeatureCollection",
            "name": "inventario_trabajo_osm_only",
            "crs": "EPSG:4326",
            "status": "PRELIMINAR_NO_CONFIRMADO",
            "features": osm_only,
        },
    )
    with (review_dir / "inventario_trabajo_osm_only.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=LAYER_DBF_COLUMNS["area"])
        w.writeheader()
        w.writerows([f["properties"] for f in osm_only])

    # 3) Tabla combinada ArcGIS (100% derivada de `facilities`, cero divergencia con la web!)
    comb_rows = [_dbf_row_for_combined(f) for f in facilities]
    comb_geoms = [f["geometry"] for f in facilities]
    comb_files = _write_layer_exports(
        tabla_dir,
        "campos_deportivos_combinados",
        COMBINED_DBF_COLUMNS,
        comb_rows,
        comb_geoms,
        "PRELIMINAR_NO_CONFIRMADO",
    )
    comb_zip = tabla_dir / "campos_deportivos_combinados_arcgis.zip"
    with zipfile.ZipFile(comb_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in comb_files:
            zf.write(tabla_dir / fname, arcname=fname)

    # Sincronizar automáticamente Frontend/public/data (soporta ejecución host y Docker)
    gj_comb_text = (tabla_dir / "campos_deportivos_combinados.geojson").read_text(encoding="utf-8")
    frontend_targets = [
        REPO_ROOT / "Frontend/public/data",
        ROOT / "frontend_public_data",
    ]
    synced_frontend = None
    if sync_frontend:
        for fdir in frontend_targets:
            if fdir.exists():
                dest = fdir / "campos_deportivos_combinados.geojson"
                dest.write_text(gj_comb_text, encoding="utf-8")
                synced_frontend = str(dest.as_posix())

    # 4) Paquetes ArcGIS preliminares separados por capa (áreas, edificios, límites + variante OSM)
    area_feats = [f for f in facilities if f["properties"]["entity_type"] == "area"]
    edif_feats = [f for f in facilities if f["properties"]["entity_type"] == "edificio"]

    area_files = _write_layer_exports(
        prelim_dir,
        "areas_preliminar",
        LAYER_DBF_COLUMNS["area"],
        [_dbf_row_for_layer("area", f) for f in area_feats],
        [f["geometry"] for f in area_feats],
        "PRELIMINAR_NO_CONFIRMADO",
    )
    edif_files = _write_layer_exports(
        prelim_dir,
        "edificios_preliminar",
        LAYER_DBF_COLUMNS["edificio"],
        [_dbf_row_for_layer("edificio", f) for f in edif_feats],
        [f["geometry"] for f in edif_feats],
        "PRELIMINAR_NO_CONFIRMADO",
    )
    bnd_files = _write_layer_exports(
        prelim_dir,
        "limites_universitarios_ref",
        LAYER_DBF_COLUMNS["limites_universitarios"],
        [_dbf_row_for_layer("limites_universitarios", b) for b in boundaries],
        [b["geometry"] for b in boundaries],
        "REFERENCIAL_OSM_NO_OFICIAL",
    )
    osm_only_files = _write_layer_exports(
        prelim_dir,
        "areas_osm_only_preliminar",
        LAYER_DBF_COLUMNS["area"],
        [f["properties"] for f in osm_only],
        [f["geometry"] for f in osm_only],
        "PRELIMINAR_NO_CONFIRMADO_OSM_ONLY",
    )

    readme_text = (
        "PAQUETE ARCGIS PRELIMINAR (DE TRABAJO) — SIG DEPORTIVO UAGRM (GRUPO 18)\n"
        "=======================================================================\n"
        "ESTADO: PRELIMINAR / NO CONFIRMADO (0 instalaciones confirmadas con evidencia).\n"
        "Este paquete comparte exactamente la misma fuente canonica que la aplicacion web.\n"
        "NO sustituye la entrega oficial confirmada de GIS/cartography/exports/.\n\n"
        "Capas incluidas (EPSG:4326, UTF-8, .shp/.shx/.dbf/.prj/.cpg + .csv + .geojson):\n"
        f"- areas_preliminar.shp             ({len(area_feats)} MultiPolygon: 13 dig. manual + 15 OSM adicionales)\n"
        f"- edificios_preliminar.shp         ({len(edif_feats)} MultiPolygon: CU-GIM01 y CU-POLI01)\n"
        f"- limites_universitarios_ref.shp   ({len(boundaries)} MultiPolygon: OFICIAL=N, ESTADO=REF_OSM)\n"
        "- puntos_interes                   (0 registros: sin accesos verificados; no se inventan)\n"
        "- vias                             (0 registros: sin senderos verificados; no se inventan)\n\n"
        "Variante 100% OpenStreetMap (ODbL, sin trazados de Google Earth Pro):\n"
        f"- areas_osm_only_preliminar.shp    ({len(osm_only)} MultiPolygon)\n\n"
        "Superficies calculadas con WGS84 Geod (equivalente a PostGIS ST_Area(geom::geography)).\n"
        "En ArcMap 10.8 / ArcGIS Pro proyectar el Data Frame a EPSG:32720 (UTM 20S) para layout metrico.\n"
    )
    (prelim_dir / "LEEME_PRELIMINAR.txt").write_text(readme_text, encoding="utf-8")

    provenance = {
        "status": "PRELIMINAR_NO_CONFIRMADO",
        "canonical_source": "GIS/data/canonical/canonical_facilities.geojson",
        "generated_at": manifest["generated_at"],
        "crs": "EPSG:4326",
        "area_method": manifest["area_method"],
        "source_sha256": manifest["source_sha256"],
        "counts": {
            "reconciled_unique_total": len(facilities),
            "areas_preliminar": len(area_feats),
            "edificios_preliminar": len(edif_feats),
            "puntos_interes_preliminar": 0,
            "vias_preliminar": 0,
            "limites_universitarios_ref": len(boundaries),
            "areas_osm_only_preliminar": len(osm_only),
            "confirmed": manifest["counts"]["confirmed"],
        },
        "packages": {
            "conciliado": "paquete_arcgis_preliminar_uagrm_g18.zip",
            "osm_only": "paquete_arcgis_osm_only_preliminar_uagrm_g18.zip",
        },
    }
    write(prelim_dir / "preliminar_provenance.json", provenance)

    # ZIP completo conciliado (servido por Backend en /api/cartografia/paquete-arcgis.zip)
    concil_zip = prelim_dir / "paquete_arcgis_preliminar_uagrm_g18.zip"
    concil_entries = sorted(
        set(area_files + edif_files + bnd_files + ["LEEME_PRELIMINAR.txt", "preliminar_provenance.json"])
    )
    with zipfile.ZipFile(concil_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in concil_entries:
            zf.write(prelim_dir / fname, arcname=fname)

    # Alias retrocompatible
    legacy_zip = prelim_dir / "paquete_preliminar_uagrm_g18.zip"
    legacy_zip.write_bytes(concil_zip.read_bytes())

    # ZIP 100% OpenStreetMap ODbL (sin geometrías de Google Earth Pro)
    osm_zip = prelim_dir / "paquete_arcgis_osm_only_preliminar_uagrm_g18.zip"
    osm_entries = sorted(
        set(osm_only_files + bnd_files + ["LEEME_PRELIMINAR.txt", "preliminar_provenance.json"])
    )
    with zipfile.ZipFile(osm_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in osm_entries:
            zf.write(prelim_dir / fname, arcname=fname)

    # 5) Verificación automática de consistencia Web (canónico) vs. ArcGIS (GeoPandas)
    from verify_consistency import run_consistency_check

    consistency = run_consistency_check(
        canonical_dir=canonical_dir,
        prelim_dir=prelim_dir,
        tabla_dir=tabla_dir,
        write_docs=write_docs,
    )

    return {
        "status": "ok",
        "dataset": dataset,
        "manifest_status": manifest["status"],
        "counts": manifest["counts"],
        "canonical_dir": str(canonical_dir.as_posix()),
        "preliminar_zip": str(concil_zip.as_posix()),
        "osm_only_zip": str(osm_zip.as_posix()),
        "combined_zip": str(comb_zip.as_posix()),
        "synced_frontend_public": synced_frontend,
        "consistency_status": consistency["status"],
        "consistency_totals": consistency["totals"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Comando único canónico: regenera la fuente unificada Web/ArcGIS, "
            "exportaciones Shapefile/CSV/GeoJSON/ZIP separadas por capa y verificación GeoPandas."
        )
    )
    parser.add_argument(
        "--dataset",
        choices=["conciliado", "osm", "confirmado"],
        default="conciliado",
        help="Conjunto a regenerar (por defecto: conciliado preliminar; 'confirmado' exige evidencia).",
    )
    args = parser.parse_args()
    result = sync_all(dataset=args.dataset)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

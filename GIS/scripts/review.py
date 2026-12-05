"""CLI de revisión humana, digitalización manual y preparación de capas de trabajo QGIS/ArcMap (Grupo 18)."""

import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from common import (
    CODE_RE,
    DATE_RE,
    DIGITIZED_DIR,
    EXPECTED_GEOM_TYPES,
    QGIS_WORK_DIR,
    RAW,
    REVIEW_DIR,
    REVIEW_MANIFEST,
    ROOT,
    VALID_ENTITY_TYPES,
    VALID_STATUSES,
    collection,
    issues,
    load_review_manifest,
    read,
    save_review_manifest,
    valid_record_id,
    validate_crs_epsg4326,
    write,
)

DEFAULT_PREVIEW_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
DEFAULT_PREVIEW_TILE_ATTRIBUTION = (
    '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors (ODbL)'
)


def _parse_bool(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    norm = str(value).strip().lower()
    if norm in {"true", "1", "s", "si", "sí", "yes"}:
        return True
    if norm in {"false", "0", "n", "no"}:
        return False
    raise ValueError(f"Valor booleano inválido: {value}")


def _extract_single_geometry(geometry_path: Path):
    data = read(geometry_path)
    if data.get("type") == "FeatureCollection":
        validate_crs_epsg4326(data)
        feats = data.get("features", [])
        if len(feats) != 1:
            raise ValueError(
                f"El archivo digitalizado debe contener exactamente 1 feature (encontrados: {len(feats)})"
            )
        geom = feats[0].get("geometry")
    elif data.get("type") == "Feature":
        geom = data.get("geometry")
    elif data.get("type") in {"Point", "LineString", "Polygon", "MultiPolygon"}:
        geom = data
    else:
        raise ValueError("Formato GeoJSON digitalizado no reconocido")
    return geom


def validate_review_entry(record_id: str, entry: dict):
    errors = []
    if not valid_record_id(record_id, allow_survey_id=True):
        errors.append(
            "El identificador debe ser OSM (node|way|relation/<id>) o levantamiento (survey/<codigo>)"
        )
    status = entry.get("status", "pendiente")
    if status not in VALID_STATUSES:
        errors.append(f"Estado inválido: {status}")
    entity_type = entry.get("entity_type", "area")
    if entity_type not in VALID_ENTITY_TYPES:
        errors.append(f"Tipo de entidad inválido: {entity_type}")
    codigo = entry.get("codigo")
    if codigo and not CODE_RE.fullmatch(codigo):
        errors.append("codigo debe contener solo mayúsculas, números y guiones")
    sede = entry.get("sede")
    if sede and not CODE_RE.fullmatch(sede):
        errors.append("sede debe contener solo mayúsculas, números y guiones")
    verified_at = entry.get("verified_at")
    if verified_at and not DATE_RE.fullmatch(verified_at):
        errors.append("verified_at debe usar formato YYYY-MM-DD")
    grupo_id = entry.get("grupo_id", 18)
    if grupo_id != 18:
        errors.append(f"Autoría incorrecta: grupo_id debe ser 18 (recibido: {grupo_id})")
    if status == "confirmado":
        if not entry.get("evidence") or not str(entry["evidence"]).strip():
            errors.append("Para confirmar una instalación se requiere evidencia verificable")
        if not verified_at:
            errors.append("Para confirmar una instalación se requiere fecha de verificación (verified_at)")
    if entry.get("geometry") is not None:
        probe = {
            "type": "Feature",
            "id": record_id,
            "properties": {"@id": record_id},
            "geometry": entry["geometry"],
        }
        geom_errors = issues(probe, allow_survey_id=True)
        errors.extend(geom_errors)
        gtype = entry["geometry"].get("type")
        if gtype not in EXPECTED_GEOM_TYPES.get(entity_type, set()):
            errors.append(
                f"Tipo geométrico {gtype} incompatible con entidad {entity_type}"
            )
    if errors:
        raise ValueError("; ".join(errors))


def init_manifest(manifest_path=REVIEW_MANIFEST):
    manifest_path = Path(manifest_path)
    (manifest_path.parent / "digitized").mkdir(parents=True, exist_ok=True)
    if manifest_path == REVIEW_MANIFEST:
        QGIS_WORK_DIR.mkdir(parents=True, exist_ok=True)
    if manifest_path.exists():
        manifest = load_review_manifest(manifest_path)
        return {"created": False, "path": str(manifest_path), "reviews": len(manifest["reviews"])}
    manifest = load_review_manifest(manifest_path)
    save_review_manifest(manifest, manifest_path)
    return {"created": True, "path": str(manifest_path), "reviews": 0}


def upsert_review(
    record_id: str,
    status: str,
    *,
    entity_type: str = "area",
    codigo: str | None = None,
    nombre: str | None = None,
    sede: str | None = None,
    tipo: str | None = None,
    material: str | None = None,
    acceso: str | None = None,
    uso: str | None = None,
    pisos: int | None = None,
    ascensor: bool | None = None,
    accesible: bool | None = None,
    techado: bool | None = None,
    sports: list[str] | None = None,
    evidence: str | None = None,
    verified_at: str | None = None,
    notes: str | None = None,
    reviewer: str | None = None,
    osm_origin: str | None = None,
    grupo_id: int = 18,
    geometry_file: Path | None = None,
    geometry_dict: dict | None = None,
    manifest_path=REVIEW_MANIFEST,
):
    manifest = load_review_manifest(manifest_path)
    existing = dict(manifest["reviews"].get(record_id, {}))

    geom = existing.get("geometry")
    geom_ref = existing.get("geometry_file")
    if geometry_file is not None or geometry_dict is not None:
        geom = _extract_single_geometry(Path(geometry_file)) if geometry_file is not None else geometry_dict
        safe_name = record_id.replace("/", "_") + ".geojson"
        target_digitized_dir = Path(manifest_path).parent / "digitized"
        dest = target_digitized_dir / safe_name
        write(
            dest,
            {
                "type": "Feature",
                "id": record_id,
                "properties": {
                    "@id": record_id,
                    "osm_origin": osm_origin or (record_id if not record_id.startswith("survey/") else None),
                    "source": "manual_digitization",
                    "grupo_id": grupo_id,
                },
                "geometry": geom,
            },
        )
        geom_ref = (
            str(dest.relative_to(ROOT).as_posix())
            if dest.is_relative_to(ROOT)
            else str(dest.as_posix())
        )

    entry = {
        "record_id": record_id,
        "source_type": "manual_survey" if record_id.startswith("survey/") else "osm",
        "osm_origin": osm_origin if osm_origin is not None else existing.get("osm_origin"),
        "status": status,
        "entity_type": entity_type or existing.get("entity_type", "area"),
        "codigo": codigo if codigo is not None else existing.get("codigo"),
        "nombre": nombre if nombre is not None else existing.get("nombre"),
        "sede": sede if sede is not None else existing.get("sede"),
        "tipo": tipo if tipo is not None else existing.get("tipo"),
        "material": material if material is not None else existing.get("material"),
        "acceso": acceso if acceso is not None else existing.get("acceso"),
        "uso": uso if uso is not None else existing.get("uso"),
        "pisos": pisos if pisos is not None else existing.get("pisos"),
        "ascensor": ascensor if ascensor is not None else existing.get("ascensor"),
        "accesible": accesible if accesible is not None else existing.get("accesible"),
        "techado": techado if techado is not None else existing.get("techado"),
        "sports": (
            [str(s).strip().lower() for s in sports if str(s).strip()]
            if sports is not None
            else existing.get("sports", [])
        ),
        "evidence": evidence if evidence is not None else existing.get("evidence"),
        "verified_at": verified_at if verified_at is not None else existing.get("verified_at"),
        "notes": notes if notes is not None else existing.get("notes"),
        "reviewer": reviewer if reviewer is not None else existing.get("reviewer"),
        "grupo_id": grupo_id,
        "geometry_file": geom_ref,
        "geometry": geom,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    validate_review_entry(record_id, entry)
    manifest["reviews"][record_id] = entry
    save_review_manifest(manifest, manifest_path)
    return entry


def _normalize_acceso_value(value) -> str | None:
    if value is None:
        return None
    low = str(value).strip().lower()
    if not low:
        return None
    return {
        "publico": "publico",
        "público": "publico",
        "yes": "publico",
        "restringido": "restringido",
        "private": "restringido",
        "privado": "restringido",
        "customers": "restringido",
        "mixto": "mixto",
        "no_definido": "no_definido",
        "no definido": "no_definido",
    }.get(low, low)


def import_reviews_csv_detailed(
    csv_path: Path,
    manifest_path=REVIEW_MANIFEST,
    *,
    dry_run: bool = False,
) -> dict:
    """Importa o valida (dry_run=True) revisiones desde CSV en formato técnico o plantilla del equipo."""
    manifest = load_review_manifest(manifest_path)
    existing_reviews = manifest.get("reviews", {})
    planned = []
    errors = []

    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row_num, row in enumerate(reader, start=2):
            record_id = (
                row.get("record_id") or row.get("RECORD_ID") or ""
            ).strip()
            status_raw = (
                row.get("status")
                or row.get("estado")
                or row.get("ESTADO")
                or ""
            ).strip().lower()
            if not record_id or not status_raw:
                continue

            existing = existing_reviews.get(record_id, {})
            entity_type = (
                (
                    row.get("entity_type")
                    or row.get("capa")
                    or row.get("CAPA")
                    or existing.get("entity_type")
                    or "area"
                )
                .strip()
                .lower()
            )
            codigo_raw = (
                row.get("codigo_instalacion")
                or row.get("codigo")
                or row.get("CODIGO")
                or existing.get("codigo")
                or ""
            ).strip().upper()
            nombre_raw = (
                row.get("nombre_corregido")
                or row.get("nombre")
                or row.get("NOMBRE")
                or ""
            ).strip()
            if not nombre_raw and row.get("nombre_actual"):
                nombre_raw = (row.get("nombre_actual") or "").strip()
            sede_raw = (
                row.get("sede")
                or row.get("SEDE")
                or existing.get("sede")
                or ""
            ).strip()
            tipo_raw = (
                row.get("categoria_corregida")
                or row.get("tipo")
                or row.get("TIPO")
                or ""
            ).strip()
            if not tipo_raw and row.get("categoria_actual"):
                tipo_raw = (row.get("categoria_actual") or "").strip()
            material_raw = (
                row.get("material")
                or row.get("MATERIAL")
                or ""
            ).strip()
            acceso_raw = (
                row.get("acceso")
                or row.get("ACCESO")
                or ""
            ).strip()
            uso_raw = (
                row.get("uso")
                or existing.get("uso")
                or ("deportivo" if entity_type == "edificio" else "")
            ).strip()
            pisos_raw = (row.get("pisos") or "").strip()
            grupo_raw = (row.get("grupo_id") or row.get("GRUPO") or "18").strip()
            evidence_raw = (
                row.get("evidence")
                or row.get("evidencia")
                or row.get("EVIDENCIA")
                or ""
            ).strip()
            verified_raw = (
                row.get("verified_at")
                or row.get("fecha_verificacion")
                or row.get("VERIFICADO")
                or ""
            ).strip()
            notes_raw = (
                row.get("notes")
                or row.get("observaciones")
                or row.get("OBSERVACIONES")
                or ""
            ).strip()
            reviewer_raw = (
                row.get("reviewer")
                or row.get("revisor")
                or row.get("REVISOR")
                or ""
            ).strip()
            osm_origin_raw = (
                row.get("osm_origin")
                or row.get("osm_id")
                or row.get("OSM_ID")
                or ""
            ).strip()
            if ";" in osm_origin_raw:
                osm_origin_raw = osm_origin_raw.split(";")[0].strip()
            if osm_origin_raw and not valid_record_id(osm_origin_raw, allow_survey_id=False):
                osm_origin_raw = existing.get("osm_origin") or ""
            geom_file = (row.get("geometry_file") or "").strip()
            sports_raw = row.get("sports") or row.get("deporte") or row.get("sport")

            item_kwargs = {
                "record_id": record_id,
                "status": status_raw,
                "entity_type": entity_type,
                "codigo": codigo_raw or None,
                "nombre": nombre_raw or None,
                "sede": _normalize_sede_value(sede_raw) if sede_raw else None,
                "tipo": _normalize_tipo_value(tipo_raw, entity_type) if tipo_raw else None,
                "material": _normalize_material_value(material_raw) if material_raw else None,
                "acceso": _normalize_acceso_value(acceso_raw) if acceso_raw else None,
                "uso": uso_raw or None,
                "pisos": int(pisos_raw) if pisos_raw else None,
                "ascensor": _parse_bool(row.get("ascensor")),
                "accesible": _parse_bool(row.get("accesible")),
                "techado": _parse_bool(row.get("techado")),
                "sports": _split_sports(sports_raw),
                "evidence": evidence_raw or None,
                "verified_at": verified_raw or None,
                "notes": notes_raw or None,
                "reviewer": reviewer_raw or None,
                "osm_origin": osm_origin_raw or None,
                "grupo_id": int(grupo_raw) if grupo_raw else 18,
                "geometry_file": Path(geom_file) if geom_file else None,
            }

            # Dry-run validation using the exact same rules as upsert_review
            try:
                candidate_entry = {
                    "record_id": record_id,
                    "status": item_kwargs["status"],
                    "entity_type": item_kwargs["entity_type"],
                    "codigo": item_kwargs["codigo"] if item_kwargs["codigo"] is not None else existing.get("codigo"),
                    "nombre": item_kwargs["nombre"] if item_kwargs["nombre"] is not None else existing.get("nombre"),
                    "sede": item_kwargs["sede"] if item_kwargs["sede"] is not None else existing.get("sede"),
                    "tipo": item_kwargs["tipo"] if item_kwargs["tipo"] is not None else existing.get("tipo"),
                    "uso": item_kwargs["uso"] if item_kwargs["uso"] is not None else existing.get("uso"),
                    "evidence": item_kwargs["evidence"] if item_kwargs["evidence"] is not None else existing.get("evidence"),
                    "verified_at": item_kwargs["verified_at"] if item_kwargs["verified_at"] is not None else existing.get("verified_at"),
                    "grupo_id": item_kwargs["grupo_id"],
                    "geometry": existing.get("geometry"),
                }
                if item_kwargs["geometry_file"] is not None:
                    candidate_entry["geometry"] = _load_geometry(item_kwargs["geometry_file"])
                validate_review_entry(record_id, candidate_entry)
            except Exception as exc:
                errors.append(f"Fila {row_num} ({record_id}): {exc}")
                continue

            planned.append(item_kwargs)

    if not dry_run:
        if errors:
            raise ValueError("; ".join(errors[:5]))
        for kw in planned:
            kw_copy = dict(kw)
            rec_id = kw_copy.pop("record_id")
            st = kw_copy.pop("status")
            upsert_review(rec_id, st, manifest_path=manifest_path, **kw_copy)

    return {
        "mode": "dry-run" if dry_run else "applied",
        "input": str(csv_path),
        "processed": len(planned),
        "by_status": {
            "confirmado": sum(1 for x in planned if x["status"] == "confirmado"),
            "pendiente": sum(1 for x in planned if x["status"] == "pendiente"),
            "descartado": sum(1 for x in planned if x["status"] == "descartado"),
        },
        "error_count": len(errors),
        "errors": errors,
    }


def import_reviews_csv(csv_path: Path, manifest_path=REVIEW_MANIFEST):
    report = import_reviews_csv_detailed(csv_path, manifest_path=manifest_path, dry_run=False)
    return report["processed"]


def _split_sports(value):
    if value is None:
        return None
    sport_aliases = {
        "futbol": "soccer",
        "fútbol": "soccer",
        "soccer": "soccer",
        "futsal": "futsal",
        "futbol sala": "futsal",
        "fútbol sala": "futsal",
        "futbol de salon": "futsal",
        "fútbol de salón": "futsal",
        "basquet": "basketball",
        "básquet": "basketball",
        "basquetbol": "basketball",
        "básquetbol": "basketball",
        "baloncesto": "basketball",
        "basketball": "basketball",
        "voleibol": "volleyball",
        "voley": "volleyball",
        "volleyball": "volleyball",
        "tenis": "tennis",
        "tennis": "tennis",
        "padel": "padel",
        "pádel": "padel",
        "raquetbol": "racquet",
        "racquet": "racquet",
        "natacion": "swimming_pool",
        "natación": "swimming_pool",
        "swimming_pool": "swimming_pool",
        "atletismo": "running",
        "running": "running",
        "multideportivo": "multi",
        "multi": "multi",
        "calistenia": "fitness",
        "acondicionamiento fisico": "fitness",
        "acondicionamiento físico": "fitness",
        "ejercicio": "fitness",
        "fitness": "fitness",
    }
    raw_items = (
        value
        if isinstance(value, list)
        else str(value).replace(",", ";").split(";")
    )
    out = []
    for item in raw_items:
        norm = str(item).strip().lower()
        if not norm:
            continue
        mapped = sport_aliases.get(norm, norm)
        if mapped not in out:
            out.append(mapped)
    return out


def _normalize_sede_value(value) -> str | None:
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    low = raw.lower()
    if low in {"cu", "ciudad universitaria", "ciudadela universitaria", "ciudadela universitaria uagrm"}:
        return "CU"
    if "campus" in low:
        return "CAMPUS"
    if "vallecito" in low:
        return "VALLECITO"
    if "museo" in low:
        return "MUSEO"
    return raw.upper()


def _normalize_material_value(value) -> str | None:
    if value is None:
        return None
    low = str(value).strip().lower()
    if not low:
        return None
    return {
        "césped natural": "cesped_natural",
        "cesped natural": "cesped_natural",
        "grass": "cesped_natural",
        "césped sintético": "cesped_sintetico",
        "cesped sintetico": "cesped_sintetico",
        "artificial_turf": "cesped_sintetico",
        "cemento": "cemento",
        "concrete": "cemento",
        "pavimento": "pavimento",
        "asphalt": "pavimento",
        "tierra": "tierra",
        "dirt": "tierra",
        "ripio": "ripio",
        "gravel": "ripio",
    }.get(low, low)


def _normalize_tipo_value(value, entity_type: str) -> str | None:
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if entity_type == "edificio":
        return None
    low = raw.lower()
    return {
        "cancha de fútbol": "CANCHA_FUTBOL",
        "cancha de futbol": "CANCHA_FUTBOL",
        "cancha de futsal": "CANCHA_MULTIPLE",
        "cancha polifuncional": "CANCHA_MULTIPLE",
        "cancha múltiple": "CANCHA_MULTIPLE",
        "cancha multiple": "CANCHA_MULTIPLE",
        "estadio": "ESTADIO",
        "polideportivo": "CENTRO_DEPORTIVO",
        "centro deportivo": "CENTRO_DEPORTIVO",
        "área de calistenia": "ESTACION_FITNESS",
        "area de calistenia": "ESTACION_FITNESS",
        "estación de ejercicio": "ESTACION_FITNESS",
        "piscina": "PISCINA",
        "pista de atletismo": "PISTA_ATLETISMO",
    }.get(low, raw.upper())


def _pick(props: dict, *keys):
    lowered = {str(k).lower(): v for k, v in props.items()}
    for k in keys:
        val = lowered.get(k.lower())
        if val is not None and str(val).strip() != "":
            return val
    return None


def import_digitized_geojson(
    geojson_path: Path,
    *,
    default_entity_type: str = "area",
    default_status: str = "pendiente",
    default_reviewer: str | None = None,
    manifest_path=REVIEW_MANIFEST,
):
    """Importa un archivo GeoJSON digitalizado en QGIS/ArcMap o exportado tras edición
    en la tabla web (1 o varios features) preservando revisiones previas y sin auto-confirmar."""
    data = read(geojson_path)
    if data.get("type") == "Feature":
        features = [data]
    elif data.get("type") == "FeatureCollection" and isinstance(data.get("features"), list):
        validate_crs_epsg4326(data)
        features = data["features"]
    else:
        raise ValueError("El archivo digitalizado debe ser GeoJSON Feature o FeatureCollection")

    if not features:
        raise ValueError("El archivo GeoJSON digitalizado no contiene geometrías")

    imported_ids = []
    for idx, feat in enumerate(features):
        props = feat.get("properties") if isinstance(feat.get("properties"), dict) else {}
        geom = feat.get("geometry")
        if not geom:
            raise ValueError(f"Feature #{idx} sin geometría")

        codigo = _pick(props, "codigo", "code")
        codigo_str = str(codigo).strip().upper() if codigo is not None else None

        rec_id_raw = _pick(props, "record_id", "@id", "id")
        if rec_id_raw:
            record_id = str(rec_id_raw).strip()
        elif codigo_str:
            record_id = f"survey/{codigo_str}"
        else:
            raise ValueError(
                f"Feature #{idx} requiere atributo record_id, @id o CODIGO para generar identificador trazable"
            )

        evidence_val = _pick(props, "evidence", "evidencia")
        verified_val = _pick(props, "verified_at", "verificado", "verificado_en")
        status_raw = str(_pick(props, "status", "estado") or default_status).strip().lower()
        # Normaliza etiquetas preliminares y nunca permite confirmar sin evidencia + fecha
        if status_raw in {"preliminar", "pendiente_revision"}:
            status = "pendiente"
        elif status_raw == "confirmado" and (not evidence_val or not verified_val):
            status = "pendiente"
        else:
            status = status_raw

        entity_type = str(
            _pick(props, "entity_type", "entidad", "capa") or default_entity_type
        ).strip().lower()
        sede = _normalize_sede_value(_pick(props, "sede_cod", "sede"))
        tipo = _normalize_tipo_value(_pick(props, "tipo", "tipo_propuesto"), entity_type)
        pisos_raw = _pick(props, "pisos")
        grupo_raw = _pick(props, "grupo_id", "grupo")
        osm_origin_raw = _pick(props, "osm_origin", "osm_id", "osm_ids")
        osm_origin_first = (
            str(osm_origin_raw).split(";")[0].strip()
            if osm_origin_raw is not None and str(osm_origin_raw).strip()
            else None
        )

        upsert_review(
            record_id,
            status,
            entity_type=entity_type,
            codigo=codigo_str,
            nombre=str(_pick(props, "nombre", "name")).strip()
            if _pick(props, "nombre", "name") is not None
            else None,
            sede=sede,
            tipo=tipo,
            material=_normalize_material_value(_pick(props, "material", "superficie")),
            acceso=str(_pick(props, "acceso")).strip().lower()
            if _pick(props, "acceso") is not None
            else None,
            uso=str(_pick(props, "uso")).strip().lower()
            if _pick(props, "uso") is not None
            else ("deportivo" if entity_type == "edificio" else None),
            pisos=int(pisos_raw) if pisos_raw is not None else None,
            ascensor=_parse_bool(_pick(props, "ascensor")),
            accesible=_parse_bool(_pick(props, "accesible")),
            techado=_parse_bool(_pick(props, "techado")),
            sports=_split_sports(_pick(props, "sports", "deporte", "sport")),
            evidence=str(evidence_val).strip() if evidence_val is not None else None,
            verified_at=str(verified_val).strip() if verified_val is not None else None,
            notes=str(_pick(props, "notes", "nota", "observaciones", "descrip")).strip()
            if _pick(props, "notes", "nota", "observaciones", "descrip") is not None
            else None,
            reviewer=str(_pick(props, "reviewer", "revisor") or default_reviewer or "").strip()
            or None,
            osm_origin=osm_origin_first,
            grupo_id=int(grupo_raw) if grupo_raw is not None else 18,
            geometry_dict=geom,
            manifest_path=manifest_path,
        )
        imported_ids.append(record_id)
    return imported_ids


def import_arcgis_edits(
    input_path: Path,
    *,
    default_entity_type: str = "area",
    default_reviewer: str = "g18-arcgis",
    apply: bool = False,
    manifest_path=REVIEW_MANIFEST,
) -> dict:
    """Importación controlada de correcciones de atributos/geometrías desde ArcGIS (.shp, .zip o .geojson).

    - Por defecto opera en modo dry-run (`apply=False`) sin modificar `review_manifest.json`.
    - Nunca modifica `GIS/data/raw/**` ni abre conexiones a Supabase.
    - Reproyecta a EPSG:4326 si la capa fue guardada en UTM 20S (EPSG:32720) u otro CRS válido.
    - Nunca confirma registros sin evidencia + fecha verificable.
    """
    import tempfile
    import zipfile
    import geopandas as gpd
    from shapely.geometry import mapping

    src = Path(input_path)
    if not src.exists():
        raise FileNotFoundError(f"Archivo de entrada no encontrado: {src}")

    tmp_ctx = None
    read_target = src
    if src.suffix.lower() == ".zip":
        tmp_ctx = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(src) as zf:
            zf.extractall(tmp_ctx.name)
        shp_candidates = sorted(Path(tmp_ctx.name).rglob("*.shp"))
        if not shp_candidates:
            tmp_ctx.cleanup()
            raise ValueError("El archivo .zip no contiene ningún Shapefile (.shp).")
        read_target = shp_candidates[0]

    try:
        gdf = gpd.read_file(read_target)
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    if gdf.empty:
        raise ValueError("La capa importada desde ArcGIS no contiene registros.")
    if gdf.crs is None:
        raise ValueError(
            "La capa ArcGIS no tiene archivo .prj / CRS definido. Define EPSG:4326 o EPSG:32720 antes de importar."
        )

    reprojected_from = None
    epsg = gdf.crs.to_epsg()
    if epsg != 4326:
        reprojected_from = str(gdf.crs)
        gdf = gdf.to_crs("EPSG:4326")

    manifest = load_review_manifest(manifest_path)
    existing_reviews = manifest.get("reviews", {})
    planned: list[dict] = []
    errors: list[str] = []

    for idx, row in gdf.iterrows():
        geom_obj = row.geometry
        if geom_obj is None or geom_obj.is_empty:
            errors.append(f"Fila #{idx}: geometría vacía")
            continue
        if not geom_obj.is_valid:
            errors.append(f"Fila #{idx}: geometría topológicamente inválida (no se repara silenciosamente)")
            continue

        props = {
            k: (None if (v is None or (isinstance(v, float) and v != v)) else v)
            for k, v in row.drop(labels=["geometry"]).to_dict().items()
        }
        codigo = _pick(props, "codigo", "code")
        codigo_str = str(codigo).strip().upper() if codigo is not None else None
        if not codigo_str or not CODE_RE.fullmatch(codigo_str):
            errors.append(f"Fila #{idx}: CODIGO ausente o inválido ({codigo!r})")
            continue

        rec_id_raw = _pick(props, "record_id", "survey_id", "@id")
        record_id = str(rec_id_raw).strip() if rec_id_raw else f"survey/{codigo_str}"
        existing = existing_reviews.get(record_id, {})

        geom_dict = mapping(geom_obj)
        gtype = geom_dict["type"]
        entity_type = str(
            _pick(props, "entity_type", "entidad", "capa")
            or existing.get("entity_type")
            or (
                "punto_interes"
                if gtype == "Point"
                else "via"
                if gtype == "LineString"
                else default_entity_type
            )
        ).strip().lower()

        if entity_type in {"area", "edificio"} and gtype == "Polygon":
            geom_dict = {"type": "MultiPolygon", "coordinates": [geom_dict["coordinates"]]}
            gtype = "MultiPolygon"

        if gtype not in EXPECTED_GEOM_TYPES.get(entity_type, set()):
            errors.append(
                f"[{codigo_str}] Geometría {gtype} incompatible con capa {entity_type} (no se inventan buffers)"
            )
            continue

        evidence_val = _pick(props, "evidence", "evidencia") or existing.get("evidence")
        verified_val = _pick(props, "verified_at", "verificado", "verificado_en") or existing.get("verified_at")
        status_raw = str(_pick(props, "status", "estado") or existing.get("status") or "pendiente").strip().lower()
        if status_raw in {"preliminar", "pendiente_revision", "ref_osm"}:
            status = "pendiente"
        elif status_raw == "confirmado" and (not evidence_val or not verified_val):
            status = "pendiente"
        elif status_raw in VALID_STATUSES:
            status = status_raw
        else:
            status = "pendiente"

        sede = _normalize_sede_value(_pick(props, "sede_cod", "sede") or existing.get("sede"))
        tipo = _normalize_tipo_value(_pick(props, "tipo", "tipo_propuesto") or existing.get("tipo"), entity_type)
        material = _normalize_material_value(_pick(props, "material", "superficie") or existing.get("material"))
        sports = _split_sports(_pick(props, "sports", "deporte", "sport")) or existing.get("sports")
        nombre = str(_pick(props, "nombre", "name") or existing.get("nombre") or codigo_str).strip()
        osm_raw = _pick(props, "osm_origin", "osm_id", "osm_ids") or existing.get("osm_origin")
        osm_first = str(osm_raw).split(";")[0].strip() if osm_raw and str(osm_raw).strip() else None
        if osm_first and not valid_record_id(osm_first, allow_survey_id=False):
            osm_first = existing.get("osm_origin")

        action = "update" if record_id in existing_reviews else "create"
        changed_fields = []
        if action == "update":
            for fld, new_val in (
                ("nombre", nombre),
                ("sede", sede),
                ("tipo", tipo),
                ("material", material),
                ("status", status),
                ("sports", sports),
            ):
                if existing.get(fld) != new_val:
                    changed_fields.append(fld)

        planned.append(
            {
                "record_id": record_id,
                "codigo": codigo_str,
                "action": action,
                "changed_fields": changed_fields,
                "entity_type": entity_type,
                "status": status,
                "nombre": nombre,
                "sede": sede,
                "tipo": tipo,
                "material": material,
                "sports": sports,
                "evidence": str(evidence_val).strip() if evidence_val else None,
                "verified_at": str(verified_val).strip() if verified_val else None,
                "osm_origin": osm_first,
                "notes": str(_pick(props, "notes", "nota", "descrip") or existing.get("notes") or "").strip() or None,
                "geom": geom_dict,
            }
        )

    if apply and not errors:
        for item in planned:
            upsert_review(
                item["record_id"],
                item["status"],
                entity_type=item["entity_type"],
                codigo=item["codigo"],
                nombre=item["nombre"],
                sede=item["sede"],
                tipo=item["tipo"],
                material=item["material"],
                uso="deportivo" if item["entity_type"] == "edificio" else None,
                sports=item["sports"],
                evidence=item["evidence"],
                verified_at=item["verified_at"],
                notes=item["notes"],
                reviewer=default_reviewer,
                osm_origin=item["osm_origin"],
                grupo_id=18,
                geometry_dict=item["geom"],
                manifest_path=manifest_path,
            )

    return {
        "mode": "applied" if (apply and not errors) else "dry-run",
        "input": str(src),
        "reprojected_from": reprojected_from,
        "target_crs": "EPSG:4326",
        "records_planned": len(planned),
        "created": sum(1 for x in planned if x["action"] == "create"),
        "updated": sum(1 for x in planned if x["action"] == "update"),
        "error_count": len(errors),
        "errors": errors,
        "records": [
            {k: v for k, v in item.items() if k != "geom"}
            for item in planned
        ],
        "next_step": (
            "Ejecutar `docker compose run --rm gis python scripts/sync_canonical.py` para regenerar la fuente canónica Web/ArcGIS."
            if (apply and not errors)
            else "Revisar el resumen y volver a ejecutar con `--apply` para escribir en review_manifest.json (no modifica raw ni Supabase)."
        ),
    }


def _flatten_for_qgis(feature):
    p = feature["properties"]
    rev = p.get("_review", {})
    return {
        "type": "Feature",
        "id": feature.get("id"),
        "properties": {
            "osm_id": p.get("@id"),
            "name": p.get("name"),
            "leisure": p.get("leisure"),
            "sport": p.get("sport"),
            "surface": p.get("surface"),
            "access": p.get("access"),
            "operator": p.get("operator"),
            "building": p.get("building"),
            "source": p.get("source"),
            "status": rev.get("status", "pendiente"),
            "candidate": bool(rev.get("candidate", False)),
            "reason": rev.get("reason", ""),
        },
        "geometry": feature["geometry"],
    }


def _build_local_preview_html(
    candidates_fc: dict,
    named_pending_fc: dict,
    spatial_candidates_fc: dict | None = None,
    *,
    tile_url: str = DEFAULT_PREVIEW_TILE_URL,
    tile_attribution: str = DEFAULT_PREVIEW_TILE_ATTRIBUTION,
) -> str:
    cand_json = json.dumps(candidates_fc, ensure_ascii=False)
    named_json = json.dumps(named_pending_fc, ensure_ascii=False)
    spatial_json = json.dumps(
        spatial_candidates_fc or {"type": "FeatureCollection", "features": []},
        ensure_ascii=False,
    )
    tile_url_json = json.dumps(tile_url, ensure_ascii=False)
    tile_attr_json = json.dumps(tile_attribution, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="referrer" content="strict-origin-when-cross-origin" />
  <title>Previsualización interna de candidatos — SIG Deportivo UAGRM (NO PUBLICADO)</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <style>
    body {{ margin: 0; font-family: system-ui, sans-serif; color: #1e293b; background: #f8fafc; }}
    .banner {{ background: #991b1b; color: #fff; padding: 10px 18px; font-weight: 700; font-size: 13px; }}
    .sub {{ background: #fef2f2; color: #7f1d1d; padding: 8px 18px; font-size: 12px; border-bottom: 1px solid #fecaca; }}
    .warn {{ display: none; background: #fef3c7; color: #78350f; padding: 8px 18px; font-size: 12px; border-bottom: 1px solid #fcd34d; }}
    .warn.show {{ display: block; }}
    #map {{ height: calc(100vh - 96px); width: 100%; background: #e2e8f0; }}
  </style>
</head>
<body>
  <div class="banner">HERRAMIENTA DE TRABAJO INTERNA — CANDIDATOS SIN VERIFICAR (NO PUBLICADO COMO DATOS OFICIALES UAGRM)</div>
  <div class="sub">Grupo 18 · Solo inspección y validación de campo. Para confirmar un elemento registrar evidencia en GIS/data/review/review_manifest.json vía scripts/review.py.</div>
  <div id="file-warning" class="warn">Aviso: abriste este archivo vía file:///. OpenStreetMap requiere servirlo mediante HTTP local (ej. <code>docker compose run --rm -p 127.0.0.1:8085:8085 gis python -m http.server 8085 --bind 0.0.0.0 --directory data/review</code> o <code>python -m http.server 8085 --bind 127.0.0.1 --directory GIS/data/review</code>) y abrir http://127.0.0.1:8085/preview_candidatos_trabajo.html.</div>
  <div id="tile-warning" class="warn">No se pudieron cargar algunas teselas del mapa base. Las capas vectoriales de candidatos siguen visibles.</div>
  <div id="map"></div>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    if (window.location.protocol === 'file:') {{
      document.getElementById('file-warning').classList.add('show');
    }}
    const candidates = {cand_json};
    const namedPending = {named_json};
    const spatialCandidates = {spatial_json};
    const tileUrl = {tile_url_json};
    const tileAttribution = {tile_attr_json};

    const map = L.map('map').setView([-17.775, -63.19], 14);
    const tileLayer = L.tileLayer(tileUrl, {{
      attribution: tileAttribution,
      maxZoom: 19
    }});
    tileLayer.on('tileerror', () => {{
      document.getElementById('tile-warning').classList.add('show');
    }});
    tileLayer.on('tileload', () => {{
      document.getElementById('tile-warning').classList.remove('show');
    }});
    tileLayer.addTo(map);

    function popupText(p) {{
      const lines = [
        'OSM ID: ' + (p.osm_id || 'N/A'),
        'Nombre OSM: ' + (p.name || 'Sin nombre'),
        'Leisure: ' + (p.leisure || '-'),
        'Sport: ' + (p.sport || '-'),
        'Operador: ' + (p.operator || '-'),
        'Estado: ' + (p.review_status || p.status || 'pendiente')
      ];
      if (p.spatial_rel) {{
        lines.push('Relación espacial: ' + p.spatial_rel + ' (' + p.distance_m + ' m)');
        lines.push('Límite candidato: ' + (p.boundary_ref || '-'));
      }}
      if (p.reason) {{
        lines.push('Motivo: ' + p.reason);
      }}
      const pre = document.createElement('pre');
      pre.style.margin = '0';
      pre.style.fontFamily = 'inherit';
      pre.style.whiteSpace = 'pre-wrap';
      pre.textContent = lines.join('\\n');
      return pre;
    }}

    const candLayer = L.geoJSON(candidates, {{
      style: {{ color: '#dc2626', weight: 3, fillOpacity: 0.3 }},
      pointToLayer: (_, ll) => L.circleMarker(ll, {{ radius: 9, color: '#dc2626', fillColor: '#f87171', fillOpacity: 0.8 }}),
      onEachFeature: (f, l) => l.bindPopup(popupText(f.properties))
    }}).addTo(map);

    const spatialLayer = L.geoJSON(spatialCandidates, {{
      style: (f) => ({{
        color: f.properties.spatial_rel === 'contenido' ? '#0f766e' : f.properties.spatial_rel === 'intersectado' ? '#2563eb' : '#7c3aed',
        weight: 2.5,
        fillOpacity: 0.25
      }}),
      pointToLayer: (_, ll) => L.circleMarker(ll, {{ radius: 7, color: '#0f766e', fillColor: '#2dd4bf', fillOpacity: 0.8 }}),
      onEachFeature: (f, l) => l.bindPopup(popupText(f.properties))
    }});
    if (spatialCandidates.features.length > 0) {{
      spatialLayer.addTo(map);
    }}

    const namedLayer = L.geoJSON(namedPending, {{
      style: {{ color: '#d97706', weight: 2, dashArray: '4 4', fillOpacity: 0.2 }},
      pointToLayer: (_, ll) => L.circleMarker(ll, {{ radius: 6, color: '#d97706', fillColor: '#fbbf24', fillOpacity: 0.7 }}),
      onEachFeature: (f, l) => l.bindPopup(popupText(f.properties))
    }});

    const overlays = {{
      'Candidatos nominales UAGRM (pendientes)': candLayer,
      'Otros elementos OSM con nombre (pendientes)': namedLayer
    }};
    if (spatialCandidates.features.length > 0) {{
      overlays['Candidatos espaciales por límite (pendientes)'] = spatialLayer;
    }}
    L.control.layers(null, overlays, {{ collapsed: false }}).addTo(map);

    const fitTarget = spatialCandidates.features.length > 0 ? spatialLayer : candLayer;
    if (fitTarget.getBounds().isValid()) {{
      map.fitBounds(fitTarget.getBounds().pad(0.35), {{ maxZoom: 16 }});
    }}
  </script>
</body>
</html>
"""


def prepare_qgis_work(
    classified_path=ROOT / "data/processed/classified.geojson",
    work_dir=QGIS_WORK_DIR,
    *,
    tile_url: str | None = None,
    tile_attribution: str | None = None,
    preview_path: Path | None = None,
):
    data = read(classified_path)
    pending = [
        _flatten_for_qgis(f)
        for f in data["features"]
        if f["properties"].get("_review", {}).get("status", "pendiente") == "pendiente"
    ]
    candidates = [f for f in pending if f["properties"]["candidate"]]
    named_pending = [
        f for f in pending if f["properties"].get("name") and not f["properties"]["candidate"]
    ]
    polys = [f for f in pending if f["geometry"]["type"] in {"Polygon", "MultiPolygon"}]
    points = [f for f in pending if f["geometry"]["type"] == "Point"]
    lines = [f for f in pending if f["geometry"]["type"] == "LineString"]

    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    cand_fc = collection(candidates, data)
    named_fc = collection(named_pending, data)
    write(work_dir / "candidates_work.geojson", cand_fc)
    write(work_dir / "pending_polygons_work.geojson", collection(polys, data))
    write(work_dir / "pending_points_work.geojson", collection(points, data))
    write(work_dir / "pending_lines_work.geojson", collection(lines, data))

    template_fields = [
        "record_id",
        "osm_name",
        "osm_leisure",
        "osm_sport",
        "osm_geom_type",
        "candidate",
        "status",
        "entity_type",
        "codigo",
        "nombre",
        "sede",
        "tipo",
        "material",
        "acceso",
        "sports",
        "evidence",
        "verified_at",
        "notes",
        "reviewer",
        "osm_origin",
        "geometry_file",
        "grupo_id",
    ]
    template_rows = []
    for f in candidates + named_pending:
        p = f["properties"]
        template_rows.append(
            {
                "record_id": p["osm_id"],
                "osm_name": p.get("name") or "",
                "osm_leisure": p.get("leisure") or "",
                "osm_sport": p.get("sport") or "",
                "osm_geom_type": f["geometry"]["type"],
                "candidate": "S" if p["candidate"] else "N",
                "status": "pendiente",
                "entity_type": {
                    "Point": "punto_interes",
                    "LineString": "via",
                }.get(f["geometry"]["type"], "area"),
                "codigo": "",
                "nombre": p.get("name") or "",
                "sede": "",
                "tipo": "",
                "material": "",
                "acceso": "",
                "sports": p.get("sport") or "",
                "evidence": "",
                "verified_at": "",
                "notes": "",
                "reviewer": "",
                "osm_origin": p["osm_id"],
                "geometry_file": "",
                "grupo_id": 18,
            }
        )
    with (work_dir / "review_template.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=template_fields)
        w.writeheader()
        w.writerows(template_rows)

    spatial_work = work_dir / "spatial_candidates_work.geojson"
    spatial_fc = read(spatial_work) if spatial_work.exists() else None

    resolved_tile_url = (
        tile_url or os.environ.get("PREVIEW_TILE_URL") or DEFAULT_PREVIEW_TILE_URL
    )
    resolved_tile_attr = (
        tile_attribution
        or os.environ.get("PREVIEW_TILE_ATTRIBUTION")
        or DEFAULT_PREVIEW_TILE_ATTRIBUTION
    )

    out_preview = Path(preview_path) if preview_path else REVIEW_DIR / "preview_candidatos_trabajo.html"
    out_preview.parent.mkdir(parents=True, exist_ok=True)
    out_preview.write_text(
        _build_local_preview_html(
            cand_fc,
            named_fc,
            spatial_fc,
            tile_url=resolved_tile_url,
            tile_attribution=resolved_tile_attr,
        ),
        encoding="utf-8",
    )

    return {
        "work_dir": str(work_dir),
        "candidates": len(candidates),
        "spatial_candidates": len(spatial_fc["features"]) if spatial_fc else 0,
        "pending_polygons": len(polys),
        "pending_points": len(points),
        "pending_lines": len(lines),
        "template_rows": len(template_rows),
        "tile_url": resolved_tile_url,
        "preview_html": str(out_preview),
    }


TEAM_REVIEW_CSV_COLUMNS = [
    "record_id",
    "codigo_instalacion",
    "nombre_actual",
    "nombre_corregido",
    "sede",
    "capa",
    "categoria_actual",
    "categoria_corregida",
    "deporte",
    "material",
    "acceso",
    "fuente",
    "osm_id",
    "area_m2",
    "relacion_espacial",
    "estado",
    "evidencia",
    "fecha_verificacion",
    "revisor",
    "observaciones",
    "recomendacion_tecnica",
    "motivo_recomendacion",
]


def _review_recommendation_for_feature(props: dict) -> tuple[str, str]:
    code = str(props.get("codigo") or "")
    rev_flag = str(props.get("revision_flag") or "")
    if code == "CAMPUS-POLI01" or rev_flag == "conflicto_osm_municipal_verificar":
        return (
            "REVISAR_CONFLICTO",
            "Contradicción con OSM way/310141580 ('Cancha Municipal', operator=gobierno). Verificar letrero/titularidad antes de decidir.",
        )
    if rev_flag == "probable_piscina_residencial_externa":
        return (
            "PROPUESTA_DESCARTE",
            "Piscina pequeña (10–56 m²) fuera del límite CU; probable piscina residencial privada. Confirmar y marcar descartado.",
        )
    if rev_flag == "aledana_fuera_de_limite_verificar_pertenencia":
        return (
            "PROPUESTA_DESCARTE_O_REVISAR",
            "Fuera del perímetro universitario OSM; probable cancha vecinal o comercial. Verificar titularidad antes de descartar.",
        )
    if code == "CU-CANCHA06":
        return (
            "CONFIRMAR_CON_EVIDENCIA",
            "Dentro de CU; coincide con OSM way/250729700. Verificar en campo si la superficie actual es césped sintético o cemento y adjuntar foto/acta.",
        )
    if code == "CU-ESTADIO01":
        return (
            "CONFIRMAR_CON_EVIDENCIA",
            "Respaldado por OSM node/4062511758 (operator=UAGRM) y portal uagrm.edu.bo (Módulo 295). Adjuntar evidencia de campo y definir geometría autorizada.",
        )
    if code in {"CU-GIM01", "CU-POLI01"}:
        return (
            "CONFIRMAR_CON_EVIDENCIA",
            "Referenciado en portal uagrm.edu.bo; sin polígono OSM. Adjuntar foto/acta de campo y definir licencia de trazado.",
        )
    if code in {"VAL-CANCHA01", "VAL-POLI01"}:
        return (
            "CONFIRMAR_CON_EVIDENCIA",
            "Contenido dentro del límite OSM El Vallecito y respaldado por noticia UAGRM; falta foto/acta presencial de verificación.",
        )
    return (
        "CONFIRMAR_CON_EVIDENCIA",
        "Dentro del recinto universitario; falta fotografía/acta de campo con fecha y definición de licencia del trazado.",
    )


def generate_team_review_kit(
    *,
    canonical_dir: Path | None = None,
    out_dir: Path = REVIEW_DIR,
) -> dict:
    """Genera plantilla CSV editable (100% compatible con `review.py import-csv`)
    y visor HTML estático local para que el equipo verifique las 30 instalaciones."""
    import html as html_mod
    from shapely.geometry import shape

    cdir = canonical_dir or (ROOT / "data/canonical")
    fac_path = cdir / "canonical_facilities.geojson"
    if not fac_path.exists():
        raise FileNotFoundError(
            f"No existe {fac_path}. Ejecuta `python scripts/sync_canonical.py` primero."
        )
    fc = read(fac_path)
    features = fc.get("features", [])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    csv_rows = []
    html_items = []
    for feat in features:
        p = feat.get("properties", {})
        rec_id = str(p.get("record_id") or feat.get("id") or "")
        code = str(p.get("codigo") or "")
        rec_code, rec_reason = _review_recommendation_for_feature(p)
        osm_refs = p.get("osm_refs") or ([p["osm_id"]] if p.get("osm_id") else [])
        osm_joined = ";".join(str(x) for x in osm_refs if x)
        geom_obj = shape(feat["geometry"])
        pt = geom_obj.representative_point()
        lon, lat = round(pt.x, 6), round(pt.y, 6)

        row = {
            "record_id": rec_id,
            "codigo_instalacion": code,
            "nombre_actual": p.get("nombre") or "",
            "nombre_corregido": "",
            "sede": p.get("sede") or "",
            "capa": p.get("entity_type") or "area",
            "categoria_actual": p.get("tipo") or "",
            "categoria_corregida": "",
            "deporte": ";".join(p.get("sports") or []),
            "material": p.get("material") or "",
            "acceso": p.get("acceso") or "",
            "fuente": p.get("fuente_codigo") or p.get("origen_datos") or "",
            "osm_id": osm_joined,
            "area_m2": p.get("area_m2_preliminar") if p.get("area_m2_preliminar") is not None else "",
            "relacion_espacial": p.get("spatial_rel") or "",
            "estado": p.get("estado_verificacion") or "pendiente",
            "evidencia": "",
            "fecha_verificacion": "",
            "revisor": "",
            "observaciones": p.get("nota") or "",
            "recomendacion_tecnica": rec_code,
            "motivo_recomendacion": rec_reason,
        }
        csv_rows.append(row)
        html_items.append(
            {
                **row,
                "lat": lat,
                "lon": lon,
                "osm_first": osm_refs[0] if osm_refs else "",
            }
        )

    csv_path = out_dir / "plantilla_revision_equipo.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=TEAM_REVIEW_CSV_COLUMNS)
        w.writeheader()
        w.writerows(csv_rows)

    rows_html = []
    for item in html_items:
        osm_link = (
            f'<a href="https://www.openstreetmap.org/{html_mod.escape(item["osm_first"])}" target="_blank" rel="noopener">OSM ({html_mod.escape(item["osm_first"])})</a>'
            if item["osm_first"]
            else "Sin objeto OSM"
        )
        pin_link = (
            f'<a href="https://www.openstreetmap.org/?mlat={item["lat"]}&amp;mlon={item["lon"]}#map=19/{item["lat"]}/{item["lon"]}" '
            f'target="_blank" rel="noopener">{item["lat"]}, {item["lon"]}</a>'
        )
        badge_cls = (
            "badge-warn"
            if item["recomendacion_tecnica"] == "REVISAR_CONFLICTO"
            else "badge-discard"
            if "DESCARTE" in item["recomendacion_tecnica"]
            else "badge-confirm"
        )
        rows_html.append(
            f'<tr data-sede="{html_mod.escape(item["sede"])}" data-rec="{html_mod.escape(item["recomendacion_tecnica"])}">'
            f'<td><code>{html_mod.escape(item["codigo_instalacion"])}</code><div class="sub">{html_mod.escape(item["record_id"])}</div></td>'
            f'<td><strong>{html_mod.escape(item["nombre_actual"])}</strong><div class="sub">{html_mod.escape(item["capa"])} · {html_mod.escape(item["categoria_actual"])}</div></td>'
            f'<td>{html_mod.escape(item["sede"])}</td>'
            f'<td>{html_mod.escape(item["deporte"] or "—")}<div class="sub">{html_mod.escape(item["material"] or "sin material")}</div></td>'
            f'<td>{item["area_m2"]} m²<div class="sub">{html_mod.escape(item["relacion_espacial"])}</div></td>'
            f'<td>{osm_link}<div class="sub">{pin_link}</div></td>'
            f'<td><span class="badge {badge_cls}">{html_mod.escape(item["recomendacion_tecnica"])}</span><div class="sub">{html_mod.escape(item["motivo_recomendacion"])}</div></td>'
            f'</tr>'
        )

    html_doc = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Guía local de revisión de campo — SIG Deportivo UAGRM (Grupo 18)</title>
<style>
  body {{ font-family: system-ui, -apple-system, Segoe UI, sans-serif; margin: 0; padding: 20px; background: #0b1220; color: #e2e8f0; }}
  h1 {{ margin: 0 0 6px; font-size: 20px; }}
  p, li {{ font-size: 13px; color: #cbd5e1; line-height: 1.5; }}
  .box {{ background: #111c30; border: 1px solid #24324a; border-radius: 10px; padding: 14px 16px; margin-bottom: 16px; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0; }}
  select, input {{ background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px; padding: 6px 10px; font-size: 13px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; background: #0f172a; border-radius: 8px; overflow: hidden; }}
  th, td {{ border-bottom: 1px solid #1e293b; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #1e293b; color: #f8fafc; position: sticky; top: 0; }}
  a {{ color: #38bdf8; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  code {{ font-family: ui-monospace, Consolas, monospace; font-size: 12px; color: #5eead4; }}
  pre {{ background: #020617; border: 1px solid #1e293b; border-radius: 6px; padding: 10px; overflow-x: auto; font-size: 12px; color: #93c5fd; }}
  .sub {{ color: #94a3b8; font-size: 11px; margin-top: 3px; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 10.5px; font-weight: 600; }}
  .badge-confirm {{ background: #064e3b; color: #6ee7b7; }}
  .badge-warn {{ background: #78350f; color: #fde68a; }}
  .badge-discard {{ background: #7f1d1d; color: #fca5a5; }}
</style>
</head>
<body>
  <h1>Tablero local de revisión de campo — SIG Deportivo UAGRM (Grupo 18)</h1>
  <p>Archivo estático local (sin servidor permanente). Ninguna recomendación confirma automáticamente una instalación.</p>

  <div class="box">
    <strong>Cómo completar la revisión del equipo en 3 pasos (sin ejecutar 30 comandos):</strong>
    <ol>
      <li>Abre <code>GIS/data/review/plantilla_revision_equipo.csv</code> en Excel, LibreOffice Calc o Google Sheets (UTF-8).</li>
      <li>Para cada fila verificada, actualiza <code>estado</code> (<code>confirmado</code>, <code>descartado</code> o <code>pendiente</code>), <code>evidencia</code> (ej. foto/acta/URL verificada), <code>fecha_verificacion</code> (<code>YYYY-MM-DD</code>), <code>revisor</code>, <code>material</code>, <code>acceso</code> y opcionalmente <code>nombre_corregido</code> / <code>categoria_corregida</code>.</li>
      <li>Valida en dry-run e importa en una sola ejecución:
        <pre>docker compose run --rm gis python scripts/review.py import-csv --input data/review/plantilla_revision_equipo.csv --dry-run
docker compose run --rm gis python scripts/review.py import-csv --input data/review/plantilla_revision_equipo.csv
docker compose run --rm gis python scripts/sync_canonical.py</pre>
      </li>
    </ol>
    <p>Fuentes institucionales públicas de referencia:
      <a href="https://www.uagrm.edu.bo/udigital/localizacion" target="_blank" rel="noopener">UAGRM Localización de Módulos</a> ·
      <a href="https://www.uagrm.edu.bo/noticias/mas-de-600-estudiantes-de-actividad-fisica-se-benefician-con-infraestructura-deportiva_ded3c0" target="_blank" rel="noopener">UAGRM Infraestructura Deportiva / El Vallecito</a>
    </p>
  </div>

  <div class="filters">
    <select id="fSede"><option value="">Todas las sedes (30)</option><option value="CU">CU (21)</option><option value="CAMPUS">CAMPUS (4)</option><option value="VALLECITO">VALLECITO (5)</option></select>
    <select id="fRec"><option value="">Todas las recomendaciones</option><option value="CONFIRMAR_CON_EVIDENCIA">Confirmar con evidencia</option><option value="REVISAR_CONFLICTO">Revisar conflicto</option><option value="PROPUESTA_DESCARTE">Propuesta descarte</option><option value="PROPUESTA_DESCARTE_O_REVISAR">Propuesta descarte / revisar</option></select>
    <input id="fSearch" type="search" placeholder="Filtrar por código, nombre o OSM…" />
  </div>

  <table id="tbl">
    <thead>
      <tr>
        <th>Código / ID</th>
        <th>Instalación / Capa</th>
        <th>Sede</th>
        <th>Deporte / Material</th>
        <th>Superficie / Relación</th>
        <th>Enlaces ubicación</th>
        <th>Recomendación técnica</th>
      </tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>
  <script>
    const fSede = document.getElementById('fSede');
    const fRec = document.getElementById('fRec');
    const fSearch = document.getElementById('fSearch');
    const rows = [...document.querySelectorAll('#tbl tbody tr')];
    function apply() {{
      const s = fSede.value, r = fRec.value, q = fSearch.value.trim().toLowerCase();
      rows.forEach(tr => {{
        const ok = (!s || tr.dataset.sede === s) && (!r || tr.dataset.rec === r) && (!q || tr.textContent.toLowerCase().includes(q));
        tr.style.display = ok ? '' : 'none';
      }});
    }}
    fSede.addEventListener('change', apply);
    fRec.addEventListener('change', apply);
    fSearch.addEventListener('input', apply);
  </script>
</body>
</html>
"""
    html_path = out_dir / "revision_instalaciones_equipo.html"
    html_path.write_text(html_doc, encoding="utf-8")
    return {
        "csv_template": str(csv_path.as_posix()),
        "html_board": str(html_path.as_posix()),
        "rows": len(csv_rows),
        "by_recommendation": {
            "CONFIRMAR_CON_EVIDENCIA": sum(1 for r in csv_rows if r["recomendacion_tecnica"] == "CONFIRMAR_CON_EVIDENCIA"),
            "REVISAR_CONFLICTO": sum(1 for r in csv_rows if r["recomendacion_tecnica"] == "REVISAR_CONFLICTO"),
            "PROPUESTA_DESCARTE": sum(1 for r in csv_rows if r["recomendacion_tecnica"] == "PROPUESTA_DESCARTE"),
            "PROPUESTA_DESCARTE_O_REVISAR": sum(1 for r in csv_rows if r["recomendacion_tecnica"] == "PROPUESTA_DESCARTE_O_REVISAR"),
        },
    }


def main():
    parser = argparse.ArgumentParser(
        description="Gestión de revisiones humanas, digitalización manual y capas de trabajo QGIS/ArcMap (Grupo 18)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Inicializa review_manifest.json sin sobrescribir revisiones existentes.")

    p_set = sub.add_parser("set", help="Registra o actualiza la revisión de una instalación.")
    p_set.add_argument("--id", required=True, dest="record_id", help="OSM ID (ej. node/4062511758) o survey/<id>")
    p_set.add_argument("--status", required=True, choices=sorted(VALID_STATUSES))
    p_set.add_argument("--entity-type", default="area", choices=sorted(VALID_ENTITY_TYPES))
    p_set.add_argument("--codigo")
    p_set.add_argument("--nombre")
    p_set.add_argument("--sede")
    p_set.add_argument("--tipo")
    p_set.add_argument("--material")
    p_set.add_argument("--acceso", choices=["publico", "restringido"])
    p_set.add_argument("--uso")
    p_set.add_argument("--pisos", type=int)
    p_set.add_argument("--ascensor")
    p_set.add_argument("--accesible")
    p_set.add_argument("--techado")
    p_set.add_argument("--sports", help="Deportes separados por coma (soccer,basketball)")
    p_set.add_argument("--evidence")
    p_set.add_argument("--verified-at")
    p_set.add_argument("--notes")
    p_set.add_argument("--reviewer")
    p_set.add_argument("--osm-origin")
    p_set.add_argument("--geometry-file", type=Path)

    p_list = sub.add_parser("list", help="Lista revisiones humanas registradas.")
    p_list.add_argument("--status", choices=sorted(VALID_STATUSES))

    p_csv = sub.add_parser(
        "import-csv",
        help="Importa revisiones desde CSV (técnico o plantilla_revision_equipo.csv) sin borrar otras entradas.",
    )
    p_csv.add_argument("--input", required=True, type=Path)
    p_csv.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida el CSV sin modificar review_manifest.json.",
    )

    p_kit = sub.add_parser(
        "generate-review-kit",
        help="Genera plantilla_revision_equipo.csv (compatible con import-csv) y revision_instalaciones_equipo.html.",
    )
    p_kit.add_argument("--out-dir", type=Path, default=REVIEW_DIR)

    p_gj = sub.add_parser(
        "import-geojson",
        help="Importa uno o varios polígonos/puntos/líneas digitalizados en QGIS o ArcMap (GeoJSON EPSG:4326).",
    )
    p_gj.add_argument("--input", required=True, type=Path)
    p_gj.add_argument("--entity-type", default="area", choices=sorted(VALID_ENTITY_TYPES))
    p_gj.add_argument("--status", default="pendiente", choices=sorted(VALID_STATUSES))
    p_gj.add_argument("--reviewer")

    p_arc = sub.add_parser(
        "import-arcgis",
        help="Importación controlada de correcciones hechas en ArcMap/ArcGIS Pro (.shp, .zip o .geojson). Dry-run por defecto.",
    )
    p_arc.add_argument("--input", required=True, type=Path)
    p_arc.add_argument("--entity-type", default="area", choices=sorted(VALID_ENTITY_TYPES))
    p_arc.add_argument("--reviewer", default="g18-arcgis")
    p_arc.add_argument(
        "--apply",
        action="store_true",
        help="Aplicar cambios validados a review_manifest.json (sin tocar raw ni Supabase).",
    )

    p_qgis = sub.add_parser("prepare-qgis", help="Genera capas de trabajo QGIS/ArcMap y previsualización interna.")
    p_qgis.add_argument("--tile-url", default=None, help="URL opcional del proveedor de teselas.")
    p_qgis.add_argument("--tile-attribution", default=None, help="Atribución opcional del proveedor de teselas.")

    args = parser.parse_args()
    if args.command == "init":
        print(json.dumps(init_manifest(), ensure_ascii=False, indent=2))
    elif args.command == "set":
        entry = upsert_review(
            args.record_id,
            args.status,
            entity_type=args.entity_type,
            codigo=args.codigo,
            nombre=args.nombre,
            sede=args.sede,
            tipo=args.tipo,
            material=args.material,
            acceso=args.acceso,
            uso=args.uso,
            pisos=args.pisos,
            ascensor=_parse_bool(args.ascensor),
            accesible=_parse_bool(args.accesible),
            techado=_parse_bool(args.techado),
            sports=_split_sports(args.sports),
            evidence=args.evidence,
            verified_at=args.verified_at,
            notes=args.notes,
            reviewer=args.reviewer,
            osm_origin=args.osm_origin,
            geometry_file=args.geometry_file,
        )
        print(json.dumps(entry, ensure_ascii=False, indent=2))
    elif args.command == "list":
        manifest = load_review_manifest()
        rows = list(manifest["reviews"].values())
        if args.status:
            rows = [r for r in rows if r.get("status") == args.status]
        print(json.dumps({"count": len(rows), "reviews": rows}, ensure_ascii=False, indent=2))
    elif args.command == "import-csv":
        report = import_reviews_csv_detailed(args.input, dry_run=args.dry_run)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if report["error_count"] > 0:
            raise SystemExit(1)
    elif args.command == "generate-review-kit":
        print(json.dumps(generate_team_review_kit(out_dir=args.out_dir), ensure_ascii=False, indent=2))
    elif args.command == "import-geojson":
        ids = import_digitized_geojson(
            args.input,
            default_entity_type=args.entity_type,
            default_status=args.status,
            default_reviewer=args.reviewer,
        )
        print(json.dumps({"imported": len(ids), "record_ids": ids}, ensure_ascii=False, indent=2))
    elif args.command == "import-arcgis":
        report = import_arcgis_edits(
            args.input,
            default_entity_type=args.entity_type,
            default_reviewer=args.reviewer,
            apply=args.apply,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if report["error_count"] > 0:
            raise SystemExit(1)
    elif args.command == "prepare-qgis":
        print(
            json.dumps(
                prepare_qgis_work(
                    tile_url=args.tile_url,
                    tile_attribution=args.tile_attribution,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

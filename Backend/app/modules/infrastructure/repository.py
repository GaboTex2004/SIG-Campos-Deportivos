import json
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.database import require_schema
from .schemas import Filters, parse_bbox


def _serialize_date(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


def _serialize_float(value):
    return float(value) if value is not None else None


def _build_bbox_clause(bbox: str | None, geom_col: str, params: dict) -> str:
    parsed = parse_bbox(bbox)
    if not parsed:
        return ""
    params["west"], params["south"], params["east"], params["north"] = parsed
    return (
        f" AND ST_Intersects({geom_col}, "
        "ST_MakeEnvelope(:west, :south, :east, :north, 4326))"
    )


def _area_feature_from_row(row, fotos: list[str] | None = None) -> dict:
    geom = row["geom_json"]
    if isinstance(geom, str):
        geom = json.loads(geom)
    props = {
        "layer": "area",
        "codigo": row["codigo"],
        "nombre": row["nombre"],
        "sede": row["sede"],
        "sede_nombre": row.get("sede_nombre"),
        "tipo": row["tipo"],
        "tipo_nombre": row.get("tipo_nombre"),
        "categoria": row.get("categoria"),
        "color": row.get("color") or "#1A7F37",
        "icono": row.get("icono"),
        "material": row.get("material"),
        "capacidad": row.get("capacidad"),
        "acceso": row.get("acceso"),
        "nota": row.get("nota"),
        "area_m2": _serialize_float(row.get("area_m2")),
        "verificado_en": _serialize_date(row.get("verificado_en")),
        "grupo_id": row.get("grupo_id"),
    }
    if fotos is not None:
        props["fotos"] = fotos
    return {
        "type": "Feature",
        "id": row["codigo"],
        "geometry": geom,
        "properties": props,
    }


def list_areas(db: Session, filters: Filters) -> dict:
    require_schema(db, ("area", "tipo_area", "sede"))
    params: dict = {}
    clauses = [
        "a.geom IS NOT NULL",
        "a.verificado",
        "a.verificado_en IS NOT NULL",
        "ta.categoria = 'deportivo'",
    ]
    if filters.q:
        params["q"] = f"%{filters.q.strip()}%"
        clauses.append(
            "(a.nombre ILIKE :q OR a.codigo ILIKE :q OR ta.nombre ILIKE :q OR COALESCE(s.nombre, '') ILIKE :q)"
        )
    if filters.sede:
        params["sede"] = filters.sede
        clauses.append("s.codigo = :sede")
    if filters.tipo:
        params["tipo"] = filters.tipo
        clauses.append("ta.codigo = :tipo")

    bbox_sql = _build_bbox_clause(filters.bbox, "a.geom", params)
    sql = f"""
        SELECT
            a.codigo,
            a.nombre,
            s.codigo AS sede,
            s.nombre AS sede_nombre,
            ta.codigo AS tipo,
            ta.nombre AS tipo_nombre,
            ta.categoria,
            ta.color,
            ta.icono,
            a.material,
            a.capacidad,
            a.acceso,
            a.nota,
            COALESCE(a.area_m2, ROUND(ST_Area(a.geom::geography)::numeric, 2)) AS area_m2,
            a.verificado_en,
            a.grupo_id,
            ST_AsGeoJSON(a.geom) AS geom_json
        FROM public.area a
        JOIN public.tipo_area ta ON ta.id = a.tipo_area_id
        LEFT JOIN public.sede s ON s.id = a.sede_id
        WHERE {' AND '.join(clauses)}{bbox_sql}
        ORDER BY a.codigo
    """
    rows = db.execute(text(sql), params).mappings().all()
    return {
        "type": "FeatureCollection",
        "crs": "EPSG:4326",
        "layer": "area",
        "features": [_area_feature_from_row(r) for r in rows],
    }


def get_area_by_code(db: Session, codigo: str) -> dict:
    require_schema(db, ("area", "tipo_area", "sede"))
    sql = """
        SELECT
            a.id,
            a.codigo,
            a.nombre,
            s.codigo AS sede,
            s.nombre AS sede_nombre,
            ta.codigo AS tipo,
            ta.nombre AS tipo_nombre,
            ta.categoria,
            ta.color,
            ta.icono,
            a.material,
            a.capacidad,
            a.acceso,
            a.nota,
            COALESCE(a.area_m2, ROUND(ST_Area(a.geom::geography)::numeric, 2)) AS area_m2,
            a.verificado_en,
            a.grupo_id,
            ST_AsGeoJSON(a.geom) AS geom_json
        FROM public.area a
        JOIN public.tipo_area ta ON ta.id = a.tipo_area_id
        LEFT JOIN public.sede s ON s.id = a.sede_id
        WHERE a.codigo = :codigo
          AND a.geom IS NOT NULL
          AND a.verificado
          AND a.verificado_en IS NOT NULL
          AND ta.categoria = 'deportivo'
        LIMIT 1
    """
    row = db.execute(text(sql), {"codigo": codigo}).mappings().first()
    if not row:
        raise HTTPException(
            404,
            detail={
                "code": "NOT_FOUND",
                "message": "Instalación deportiva no encontrada.",
            },
        )
    return _area_feature_from_row(row)


def list_edificios(db: Session, filters: Filters) -> dict:
    require_schema(db, ("edificio", "sede"))
    params: dict = {}
    clauses = [
        "e.geom IS NOT NULL",
        "e.verificado",
        "e.verificado_en IS NOT NULL",
        "e.uso = 'deportivo'",
    ]
    if filters.q:
        params["q"] = f"%{filters.q.strip()}%"
        clauses.append(
            "(e.nombre ILIKE :q OR e.codigo ILIKE :q OR array_to_string(COALESCE(e.alias, ARRAY[]::text[]), ' ') ILIKE :q OR COALESCE(s.nombre, '') ILIKE :q)"
        )
    if filters.sede:
        params["sede"] = filters.sede
        clauses.append("s.codigo = :sede")

    bbox_sql = _build_bbox_clause(filters.bbox, "e.geom", params)
    sql = f"""
        SELECT
            e.codigo,
            e.nombre,
            e.alias,
            s.codigo AS sede,
            s.nombre AS sede_nombre,
            e.uso,
            e.pisos,
            e.ascensor,
            e.descripcion,
            COALESCE(e.area_m2, ROUND(ST_Area(e.geom::geography)::numeric, 2)) AS area_m2,
            e.grupo_id,
            ST_AsGeoJSON(e.geom) AS geom_json
        FROM public.edificio e
        LEFT JOIN public.sede s ON s.id = e.sede_id
        WHERE {' AND '.join(clauses)}{bbox_sql}
        ORDER BY e.codigo
    """
    rows = db.execute(text(sql), params).mappings().all()
    features = []
    for row in rows:
        geom = row["geom_json"]
        if isinstance(geom, str):
            geom = json.loads(geom)
        features.append(
            {
                "type": "Feature",
                "id": row["codigo"],
                "geometry": geom,
                "properties": {
                    "layer": "edificio",
                    "codigo": row["codigo"],
                    "nombre": row["nombre"],
                    "alias": row.get("alias") or [],
                    "sede": row["sede"],
                    "sede_nombre": row.get("sede_nombre"),
                    "tipo": "EDIFICIO_DEPORTIVO",
                    "tipo_nombre": "Edificio deportivo",
                    "uso": row["uso"],
                    "pisos": row.get("pisos"),
                    "ascensor": row.get("ascensor"),
                    "descripcion": row.get("descripcion"),
                    "color": "#1D4ED8",
                    "area_m2": _serialize_float(row.get("area_m2")),
                    "grupo_id": row.get("grupo_id"),
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "crs": "EPSG:4326",
        "layer": "edificio",
        "features": features,
    }

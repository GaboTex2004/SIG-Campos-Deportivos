import json
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.database import require_schema
from app.modules.catalogs.repository import list_leyenda, list_sedes
from app.modules.infrastructure.repository import list_areas, list_edificios
from app.modules.infrastructure.schemas import Filters, parse_bbox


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


def list_puntos_interes(db: Session, filters: Filters) -> dict:
    require_schema(db, ("punto_interes", "tipo_punto", "sede"))
    params: dict = {}
    clauses = ["p.geom IS NOT NULL", "p.verificado", "p.verificado_en IS NOT NULL"]
    if filters.q:
        params["q"] = f"%{filters.q.strip()}%"
        clauses.append(
            "(COALESCE(p.nombre, '') ILIKE :q OR p.codigo ILIKE :q OR tp.nombre ILIKE :q OR COALESCE(s.nombre, '') ILIKE :q)"
        )
    if filters.sede:
        params["sede"] = filters.sede
        clauses.append("s.codigo = :sede")
    if filters.tipo:
        params["tipo"] = filters.tipo
        clauses.append("tp.codigo = :tipo")

    bbox_sql = _build_bbox_clause(filters.bbox, "p.geom", params)
    sql = f"""
        SELECT
            p.codigo,
            p.nombre,
            s.codigo AS sede,
            s.nombre AS sede_nombre,
            tp.codigo AS tipo,
            tp.nombre AS tipo_nombre,
            tp.categoria,
            tp.color,
            tp.icono,
            p.piso,
            p.accesible,
            p.area_m2,
            p.nota,
            p.verificado_en,
            p.evidencia,
            p.fuente,
            p.osm_id,
            p.grupo_id,
            ST_AsGeoJSON(p.geom) AS geom_json
        FROM public.punto_interes p
        JOIN public.tipo_punto tp ON tp.id = p.tipo_punto_id
        LEFT JOIN public.sede s ON s.id = p.sede_id
        WHERE {' AND '.join(clauses)}{bbox_sql}
        ORDER BY p.codigo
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
                    "layer": "punto_interes",
                    "estado_verificacion": "confirmado",
                    "es_nombre_oficial": True,
                    "codigo": row["codigo"],
                    "osm_id": row.get("osm_id"),
                    "procedencia": row.get("fuente") or "Esquema propio SIG UAGRM (Grupo 18)",
                    "evidencia": row.get("evidencia"),
                    "nombre": row["nombre"] or row.get("tipo_nombre") or row["codigo"],
                    "sede": row["sede"],
                    "sede_nombre": row.get("sede_nombre"),
                    "tipo": row["tipo"],
                    "tipo_nombre": row.get("tipo_nombre"),
                    "categoria": row.get("categoria"),
                    "color": row.get("color") or "#24292F",
                    "icono": row.get("icono"),
                    "piso": row.get("piso"),
                    "accesible": row.get("accesible"),
                    "area_m2": _serialize_float(row.get("area_m2")),
                    "nota": row.get("nota"),
                    "verificado_en": _serialize_date(row.get("verificado_en")),
                    "grupo_id": row.get("grupo_id"),
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "crs": "EPSG:4326",
        "layer": "punto_interes",
        "features": features,
    }


def list_vias(db: Session, filters: Filters) -> dict:
    require_schema(db, ("via", "tipo_via", "sede"))
    params: dict = {}
    clauses = ["v.geom IS NOT NULL", "v.verificado", "v.verificado_en IS NOT NULL"]
    if filters.q:
        params["q"] = f"%{filters.q.strip()}%"
        clauses.append(
            "(COALESCE(v.nombre, '') ILIKE :q OR v.codigo ILIKE :q OR tv.nombre ILIKE :q OR COALESCE(s.nombre, '') ILIKE :q)"
        )
    if filters.sede:
        params["sede"] = filters.sede
        clauses.append("s.codigo = :sede")
    if filters.tipo:
        params["tipo"] = filters.tipo
        clauses.append("tv.codigo = :tipo")

    bbox_sql = _build_bbox_clause(filters.bbox, "v.geom", params)
    sql = f"""
        SELECT
            v.codigo,
            v.nombre,
            s.codigo AS sede,
            s.nombre AS sede_nombre,
            tv.codigo AS tipo,
            tv.nombre AS tipo_nombre,
            tv.categoria,
            tv.color,
            tv.icono,
            v.superficie,
            v.techado,
            v.accesible,
            v.longitud_m,
            v.area_m2,
            v.perimetro_m,
            v.verificado_en,
            v.evidencia,
            v.fuente,
            v.osm_id,
            v.grupo_id,
            ST_AsGeoJSON(v.geom) AS geom_json
        FROM public.via v
        JOIN public.tipo_via tv ON tv.id = v.tipo_via_id
        LEFT JOIN public.sede s ON s.id = v.sede_id
        WHERE {' AND '.join(clauses)}{bbox_sql}
        ORDER BY v.codigo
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
                    "layer": "via",
                    "estado_verificacion": "confirmado",
                    "es_nombre_oficial": True,
                    "codigo": row["codigo"],
                    "osm_id": row.get("osm_id"),
                    "procedencia": row.get("fuente") or "Esquema propio SIG UAGRM (Grupo 18)",
                    "evidencia": row.get("evidencia"),
                    "nombre": row["nombre"] or row.get("tipo_nombre") or row["codigo"],
                    "sede": row["sede"],
                    "sede_nombre": row.get("sede_nombre"),
                    "tipo": row["tipo"],
                    "tipo_nombre": row.get("tipo_nombre"),
                    "categoria": row.get("categoria"),
                    "color": row.get("color") or "#A0522D",
                    "icono": row.get("icono"),
                    "superficie": row.get("superficie"),
                    "techado": row.get("techado"),
                    "accesible": row.get("accesible"),
                    "longitud_m": _serialize_float(row.get("longitud_m")),
                    "area_m2": _serialize_float(row.get("area_m2")),
                    "perimetro_m": _serialize_float(row.get("perimetro_m")),
                    "verificado_en": _serialize_date(row.get("verificado_en")),
                    "grupo_id": row.get("grupo_id"),
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "crs": "EPSG:4326",
        "layer": "via",
        "features": features,
    }


def get_map_geojson(db: Session, filters: Filters) -> dict:
    require_schema(db)
    areas = list_areas(db, filters)
    edificios = list_edificios(db, filters)
    puntos = list_puntos_interes(db, filters)
    vias = list_vias(db, filters)
    confirmed_total = (
        len(areas["features"])
        + len(edificios["features"])
        + len(puntos["features"])
        + len(vias["features"])
    )
    return {
        "crs": "EPSG:4326",
        "mode": "postgis",
        "data_source": "postgis",
        "counts": {
            "confirmed": confirmed_total,
            "pending_candidates": 0,
            "discarded_excluded": 0,
            "boundaries": 0,
        },
        "layers": {
            "areas": areas,
            "edificios": edificios,
            "puntos_interes": puntos,
            "vias": vias,
        },
        "sedes": list_sedes(db)["items"],
        "leyenda": list_leyenda(db)["items"],
    }

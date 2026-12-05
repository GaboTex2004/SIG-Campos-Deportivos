from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.database import require_schema


def list_sedes(db: Session) -> dict:
    require_schema(db, ("sede",))
    rows = (
        db.execute(
            text(
                """
                SELECT
                    codigo,
                    nombre,
                    tipo,
                    municipio,
                    direccion,
                    area_m2,
                    CASE
                        WHEN geom IS NOT NULL THEN ARRAY[
                            ST_XMin(geom),
                            ST_YMin(geom),
                            ST_XMax(geom),
                            ST_YMax(geom)
                        ]
                        ELSE NULL
                    END AS bbox
                FROM public.sede
                ORDER BY codigo
                """
            )
        )
        .mappings()
        .all()
    )
    items = [
        {
            "codigo": r["codigo"],
            "nombre": r["nombre"],
            "tipo": r.get("tipo"),
            "municipio": r.get("municipio"),
            "direccion": r.get("direccion"),
            "area_m2": float(r["area_m2"]) if r.get("area_m2") is not None else None,
            "bbox": list(r["bbox"]) if r.get("bbox") else None,
        }
        for r in rows
    ]
    return {"items": items}


def _fetch_catalog_table(db: Session, table_name: str) -> list[dict]:
    assert table_name in {"tipo_area", "tipo_punto", "tipo_via"}
    rows = (
        db.execute(
            text(
                f"""
                SELECT codigo, nombre, categoria, color, icono, orden, descripcion
                FROM public.{table_name}
                ORDER BY orden NULLS LAST, codigo
                """
            )
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def list_catalogos(db: Session) -> dict:
    require_schema(db, ("tipo_area", "tipo_punto", "tipo_via"))
    return {
        "tipo_area": _fetch_catalog_table(db, "tipo_area"),
        "tipo_punto": _fetch_catalog_table(db, "tipo_punto"),
        "tipo_via": _fetch_catalog_table(db, "tipo_via"),
    }


def list_leyenda(db: Session) -> dict:
    require_schema(db, ("tipo_area", "tipo_punto", "tipo_via"))
    catalogs = list_catalogos(db)
    grouped: dict[tuple[str, str], dict] = {}
    layer_map = (
        ("area", catalogs["tipo_area"]),
        ("punto_interes", catalogs["tipo_punto"]),
        ("via", catalogs["tipo_via"]),
    )
    for layer_name, rows in layer_map:
        for row in rows:
            key = (layer_name, row["categoria"])
            if key not in grouped:
                grouped[key] = {
                    "capa": layer_name,
                    "categoria": row["categoria"],
                    "color": row["color"],
                    "icono": row.get("icono"),
                    "tipos": [],
                }
            grouped[key]["tipos"].append(
                {"codigo": row["codigo"], "nombre": row["nombre"]}
            )
    items = list(grouped.values())
    items.append(
        {
            "capa": "edificio",
            "categoria": "deportivo",
            "color": "#1D4ED8",
            "icono": "building",
            "tipos": [{"codigo": "EDIFICIO_DEPORTIVO", "nombre": "Coliseo / Gimnasio techado"}],
        }
    )
    return {"items": items}

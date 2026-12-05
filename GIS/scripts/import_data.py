"""Preflight y carga transaccional de instalaciones confirmadas al esquema propio.

Uso seguro:
    python scripts/import_data.py                 # dry-run (no abre conexión)
    SIG_ALLOW_DB_WRITE=1 python scripts/import_data.py --execute

`--execute` exige DATABASE_URL, autorización explícita (SIG_ALLOW_DB_WRITE=1),
esquema instalado y dry-run sin errores. Toda la carga ocurre en una sola
transacción: cualquier error provoca rollback total.
"""

import argparse
import json
import os
from collections import Counter
from pathlib import Path

from common import (
    CODE_RE,
    OSM_ID_RE,
    PROCESSED_DIR,
    ROOT,
    VALID_ENTITY_TYPES,
    digest,
    issues,
    read,
    write,
)

ENTITY_REQUIRED_GEOM = {
    "area": "MultiPolygon",
    "edificio": "MultiPolygon",
    "punto_interes": "Point",
    "via": "LineString",
}

# Códigos del catálogo `deporte` (español) <- códigos de la API/OSM (inglés).
SPORT_TO_DEPORTE = {
    "soccer": "FUTBOL",
    "futbol": "FUTBOL",
    "fútbol": "FUTBOL",
    "futsal": "FUTBOL_SALA",
    "futbol_sala": "FUTBOL_SALA",
    "basketball": "BASQUET",
    "basquet": "BASQUET",
    "básquet": "BASQUET",
    "volleyball": "VOLEIBOL",
    "voleibol": "VOLEIBOL",
    "tennis": "TENIS",
    "tenis": "TENIS",
    "padel": "PADEL",
    "pádel": "PADEL",
    "racquet": "RAQUETBOL",
    "raquetbol": "RAQUETBOL",
    "swimming_pool": "NATACION",
    "natacion": "NATACION",
    "natación": "NATACION",
    "running": "ATLETISMO",
    "atletismo": "ATLETISMO",
    "multi": "MULTIDEPORTIVO",
    "multideportivo": "MULTIDEPORTIVO",
    "fitness": "FITNESS",
}

REQUIRED_TABLES = {
    "schema_version",
    "sede",
    "tipo_area",
    "tipo_punto",
    "tipo_via",
    "deporte",
    "area",
    "edificio",
    "punto_interes",
    "via",
    "area_deporte",
    "carga",
}

ACCESS_VALUES = {"publico", "restringido", "mixto", "no_definido"}


def _sport_codes(value) -> list[str]:
    if not isinstance(value, list):
        return []
    codes: list[str] = []
    for sport in value:
        code = SPORT_TO_DEPORTE.get(str(sport).strip().lower())
        if code and code not in codes:
            codes.append(code)
    return codes


def dry_run(data):
    errors = []
    codes_by_layer = {layer: set() for layer in VALID_ENTITY_TYPES}
    layer_counts = Counter()

    for idx, f in enumerate(data.get("features", [])):
        p = f.get("properties", {})
        n = p.get("_normalized", {})
        review = p.get("_review", {})
        rec_id = p.get("@id", f"index:{idx}")

        geom_errors = issues(f, allow_survey_id=True)
        for e in geom_errors:
            errors.append(f"[{rec_id}] {e}")

        entity_type = n.get("entity_type") or review.get("entity_type") or "area"
        if entity_type not in VALID_ENTITY_TYPES:
            errors.append(f"[{rec_id}] Tipo de entidad inválido: {entity_type}")
            continue
        layer_counts[entity_type] += 1

        expected_geom = ENTITY_REQUIRED_GEOM[entity_type]
        actual_geom = f.get("geometry", {}).get("type")
        if actual_geom != expected_geom:
            errors.append(
                f"[{rec_id}] Entidad {entity_type} requiere {expected_geom} (recibido: {actual_geom})"
            )

        code = n.get("codigo")
        if not code or not CODE_RE.fullmatch(code):
            errors.append(f"[{rec_id}] Código común requerido (mayúsculas, números y guiones)")
        elif code in codes_by_layer[entity_type]:
            errors.append(f"[{rec_id}] Código repetido en capa {entity_type}: {code}")
        else:
            codes_by_layer[entity_type].add(code)

        if review.get("status") != "confirmado" or not review.get("evidence"):
            errors.append(f"[{rec_id}] Evidencia de pertenencia confirmada ausente")
        if not review.get("verified_at"):
            errors.append(f"[{rec_id}] Fecha de verificación (verified_at) ausente")

        if not n.get("sede"):
            errors.append(f"[{rec_id}] Resolver FK por código de sede obligatorio")
        if entity_type in {"area", "punto_interes", "via"} and not n.get("tipo_propuesto"):
            errors.append(f"[{rec_id}] Resolver FK por código de tipo obligatorio para {entity_type}")
        if entity_type == "edificio" and not n.get("uso"):
            errors.append(f"[{rec_id}] Campo uso obligatorio para edificio")
        if n.get("grupo_id") != 18:
            errors.append(f"[{rec_id}] Autoría incorrecta (se requiere grupo_id=18)")

        sports = n.get("sports") or []
        if not isinstance(sports, list):
            errors.append(f"[{rec_id}] Campo sports debe ser una lista")
        else:
            unknown = [s for s in sports if str(s).strip().lower() not in SPORT_TO_DEPORTE]
            if unknown:
                errors.append(f"[{rec_id}] Deporte sin equivalencia en catálogo: {unknown}")

    rows = len(data.get("features", []))
    return {
        "mode": "dry-run",
        "rows": rows,
        "by_layer": dict(layer_counts),
        "eligible": not errors and rows > 0,
        "error_count": len(errors),
        "errors": errors,
    }


def _norm_access(value) -> str:
    value = str(value).strip().lower() if value is not None else ""
    return value if value in ACCESS_VALUES else "no_definido"


def _row_context(feature):
    p = feature.get("properties", {})
    n = p.get("_normalized", {})
    rev = p.get("_review", {})
    raw_osm = n.get("osm_origin") or rev.get("osm_origin")
    valid_osm = (
        str(raw_osm)
        if isinstance(raw_osm, str) and OSM_ID_RE.fullmatch(raw_osm)
        else None
    )
    alias_raw = n.get("alias") if n.get("alias") is not None else rev.get("alias")
    alias_list = (
        [str(a).strip() for a in alias_raw if str(a).strip()]
        if isinstance(alias_raw, list)
        else []
    )
    return {
        "codigo": n.get("codigo") or rev.get("codigo"),
        "nombre": n.get("nombre") or rev.get("nombre") or p.get("name"),
        "alias": alias_list,
        "sede": n.get("sede") or rev.get("sede"),
        "tipo": n.get("tipo_propuesto") or rev.get("tipo"),
        "material": n.get("material") or rev.get("material"),
        "capacidad": n.get("capacidad") if n.get("capacidad") is not None else rev.get("capacidad"),
        "acceso": _norm_access(n.get("acceso") or rev.get("acceso")),
        "uso": n.get("uso") or rev.get("uso") or "deportivo",
        "pisos": n.get("pisos") if n.get("pisos") is not None else rev.get("pisos"),
        "piso": n.get("piso") if n.get("piso") is not None else rev.get("piso"),
        "ascensor": n.get("ascensor") if n.get("ascensor") is not None else rev.get("ascensor"),
        "accesible": n.get("accesible") if n.get("accesible") is not None else rev.get("accesible"),
        "techado": n.get("techado") if n.get("techado") is not None else rev.get("techado"),
        "nota": n.get("nota") or rev.get("notes"),
        "area_m2": n.get("area_m2"),
        "longitud_m": n.get("longitud_m"),
        "sports": _sport_codes(n.get("sports")),
        "evidencia": rev.get("evidence"),
        "verificado_en": rev.get("verified_at"),
        "osm_id": valid_osm,
        "fuente": (
            "Digitalización manual Grupo 18"
            if rev.get("source_type") == "manual_survey"
            else "OpenStreetMap (ODbL)"
        ),
        "geom": json.dumps(feature["geometry"], ensure_ascii=False, allow_nan=False),
    }


def execute(
    data,
    *,
    source_path: Path,
    database_url: str | None = None,
    allow_write: bool = False,
    prune_stale: bool = True,
):
    """Carga transaccional e idempotente por `codigo`. No se ejecuta sin autorización.

    Cuando `prune_stale=True` (por defecto), elimina únicamente filas obsoletas de
    `grupo_id = 18` cuyos códigos ya no formen parte del conjunto confirmado actual
    (por ejemplo si una instalación volvió a `pendiente`, fue `descartada` o fue
    reemplazada), sin tocar jamás registros de otros grupos.
    """
    report = dry_run(data)
    if report["error_count"] or not report["eligible"]:
        detail = "; ".join(report["errors"][:10]) or "sin registros elegibles"
        raise ValueError(f"Dry-run inválido; no se abre transacción: {detail}")
    if not allow_write:
        raise PermissionError(
            "Importación bloqueada: falta autorización explícita. "
            "Defina SIG_ALLOW_DB_WRITE=1 solo cuando el usuario autorice la escritura."
        )
    url = database_url or os.environ.get("DATABASE_URL")
    if not url:
        raise ValueError("DATABASE_URL no configurada; no se abre conexión")

    from sqlalchemy import create_engine, text

    engine = create_engine(url, pool_pre_ping=True)
    counts = Counter()
    codes_by_layer: dict[str, list[str]] = {layer: [] for layer in VALID_ENTITY_TYPES}

    with engine.begin() as conn:
        present = {
            row[0]
            for row in conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = current_schema()")
            )
        }
        missing = sorted(REQUIRED_TABLES - present)
        if missing:
            raise RuntimeError(
                "Esquema propio pendiente o incompleto; faltan tablas: " + ", ".join(missing)
            )

        sede_ids = dict(conn.execute(text("SELECT codigo, id FROM sede")).all())
        tipo_area_ids = dict(conn.execute(text("SELECT codigo, id FROM tipo_area")).all())
        tipo_punto_ids = dict(conn.execute(text("SELECT codigo, id FROM tipo_punto")).all())
        tipo_via_ids = dict(conn.execute(text("SELECT codigo, id FROM tipo_via")).all())
        deporte_ids = dict(conn.execute(text("SELECT codigo, id FROM deporte")).all())

        for feature in data.get("features", []):
            ctx = _row_context(feature)
            props = feature.get("properties", {})
            layer = (
                props.get("_normalized", {}).get("entity_type")
                or props.get("_review", {}).get("entity_type")
                or "area"
            )
            codigo = ctx["codigo"]
            sede_id = sede_ids.get(ctx["sede"])
            if sede_id is None:
                raise ValueError(f"[{codigo}] Sede inexistente en catálogo: {ctx['sede']}")

            if layer == "area":
                tipo_id = tipo_area_ids.get(ctx["tipo"])
                if tipo_id is None:
                    raise ValueError(f"[{codigo}] tipo_area inexistente: {ctx['tipo']}")
                sport_ids = [deporte_ids[s] for s in ctx["sports"] if s in deporte_ids]
                row = conn.execute(
                    text(
                        """
                        INSERT INTO area (
                            codigo, nombre, tipo_area_id, sede_id, deporte_principal_id,
                            material, capacidad, acceso, techado, area_m2, verificado,
                            evidencia, verificado_en, fuente, osm_id, nota, geom, grupo_id
                        ) VALUES (
                            :codigo, :nombre, :tipo_id, :sede_id, :deporte_principal_id,
                            :material, :capacidad, :acceso, :techado, :area_m2, TRUE,
                            :evidencia, :verificado_en, :fuente, :osm_id, :nota,
                            ST_SetSRID(ST_GeomFromGeoJSON(:geom), 4326), 18
                        )
                        ON CONFLICT (codigo) DO UPDATE SET
                            nombre = EXCLUDED.nombre,
                            tipo_area_id = EXCLUDED.tipo_area_id,
                            sede_id = EXCLUDED.sede_id,
                            deporte_principal_id = EXCLUDED.deporte_principal_id,
                            material = EXCLUDED.material,
                            capacidad = EXCLUDED.capacidad,
                            acceso = EXCLUDED.acceso,
                            techado = EXCLUDED.techado,
                            area_m2 = EXCLUDED.area_m2,
                            verificado = EXCLUDED.verificado,
                            evidencia = EXCLUDED.evidencia,
                            verificado_en = EXCLUDED.verificado_en,
                            fuente = EXCLUDED.fuente,
                            osm_id = EXCLUDED.osm_id,
                            nota = EXCLUDED.nota,
                            geom = EXCLUDED.geom,
                            grupo_id = EXCLUDED.grupo_id
                        RETURNING id
                        """
                    ),
                    {
                        **ctx,
                        "nombre": ctx["nombre"] or codigo,
                        "tipo_id": tipo_id,
                        "sede_id": sede_id,
                        "deporte_principal_id": sport_ids[0] if sport_ids else None,
                        "techado": bool(ctx["techado"]),
                    },
                ).scalar_one()
                conn.execute(text("DELETE FROM area_deporte WHERE area_id = :id"), {"id": row})
                for deporte_id in sport_ids:
                    conn.execute(
                        text(
                            "INSERT INTO area_deporte (area_id, deporte_id) "
                            "VALUES (:area_id, :deporte_id) ON CONFLICT DO NOTHING"
                        ),
                        {"area_id": row, "deporte_id": deporte_id},
                    )

            elif layer == "edificio":
                conn.execute(
                    text(
                        """
                        INSERT INTO edificio (
                            codigo, nombre, alias, sede_id, uso, pisos, ascensor,
                            descripcion, area_m2, verificado, evidencia, verificado_en,
                            fuente, osm_id, nota, geom, grupo_id
                        ) VALUES (
                            :codigo, :nombre, :alias, :sede_id, :uso, :pisos, :ascensor,
                            :descripcion, :area_m2, TRUE, :evidencia, :verificado_en,
                            :fuente, :osm_id, :nota,
                            ST_SetSRID(ST_GeomFromGeoJSON(:geom), 4326), 18
                        )
                        ON CONFLICT (codigo) DO UPDATE SET
                            nombre = EXCLUDED.nombre,
                            alias = EXCLUDED.alias,
                            sede_id = EXCLUDED.sede_id,
                            uso = EXCLUDED.uso,
                            pisos = EXCLUDED.pisos,
                            ascensor = EXCLUDED.ascensor,
                            descripcion = EXCLUDED.descripcion,
                            area_m2 = EXCLUDED.area_m2,
                            verificado = EXCLUDED.verificado,
                            evidencia = EXCLUDED.evidencia,
                            verificado_en = EXCLUDED.verificado_en,
                            fuente = EXCLUDED.fuente,
                            osm_id = EXCLUDED.osm_id,
                            nota = EXCLUDED.nota,
                            geom = EXCLUDED.geom,
                            grupo_id = EXCLUDED.grupo_id
                        """
                    ),
                    {
                        **ctx,
                        "nombre": ctx["nombre"] or codigo,
                        "sede_id": sede_id,
                        "descripcion": ctx["nota"],
                    },
                )

            elif layer == "punto_interes":
                tipo_id = tipo_punto_ids.get(ctx["tipo"])
                if tipo_id is None:
                    raise ValueError(f"[{codigo}] tipo_punto inexistente: {ctx['tipo']}")
                conn.execute(
                    text(
                        """
                        INSERT INTO punto_interes (
                            codigo, nombre, tipo_punto_id, sede_id, piso, accesible,
                            area_m2, nota, verificado, evidencia, verificado_en, fuente,
                            osm_id, geom, grupo_id
                        ) VALUES (
                            :codigo, :nombre, :tipo_id, :sede_id, :piso, :accesible,
                            NULL, :nota, TRUE, :evidencia, :verificado_en, :fuente,
                            :osm_id, ST_SetSRID(ST_GeomFromGeoJSON(:geom), 4326), 18
                        )
                        ON CONFLICT (codigo) DO UPDATE SET
                            nombre = EXCLUDED.nombre,
                            tipo_punto_id = EXCLUDED.tipo_punto_id,
                            sede_id = EXCLUDED.sede_id,
                            piso = EXCLUDED.piso,
                            accesible = EXCLUDED.accesible,
                            nota = EXCLUDED.nota,
                            verificado = EXCLUDED.verificado,
                            evidencia = EXCLUDED.evidencia,
                            verificado_en = EXCLUDED.verificado_en,
                            fuente = EXCLUDED.fuente,
                            osm_id = EXCLUDED.osm_id,
                            geom = EXCLUDED.geom,
                            grupo_id = EXCLUDED.grupo_id
                        """
                    ),
                    {**ctx, "tipo_id": tipo_id, "sede_id": sede_id},
                )

            elif layer == "via":
                tipo_id = tipo_via_ids.get(ctx["tipo"])
                if tipo_id is None:
                    raise ValueError(f"[{codigo}] tipo_via inexistente: {ctx['tipo']}")
                conn.execute(
                    text(
                        """
                        INSERT INTO via (
                            codigo, nombre, tipo_via_id, sede_id, superficie, techado,
                            accesible, longitud_m, area_m2, perimetro_m, verificado,
                            evidencia, verificado_en, fuente, osm_id, nota, geom, grupo_id
                        ) VALUES (
                            :codigo, :nombre, :tipo_id, :sede_id, :material, :techado,
                            :accesible, :longitud_m, NULL, NULL, TRUE,
                            :evidencia, :verificado_en, :fuente, :osm_id, :nota,
                            ST_SetSRID(ST_GeomFromGeoJSON(:geom), 4326), 18
                        )
                        ON CONFLICT (codigo) DO UPDATE SET
                            nombre = EXCLUDED.nombre,
                            tipo_via_id = EXCLUDED.tipo_via_id,
                            sede_id = EXCLUDED.sede_id,
                            superficie = EXCLUDED.superficie,
                            techado = EXCLUDED.techado,
                            accesible = EXCLUDED.accesible,
                            longitud_m = EXCLUDED.longitud_m,
                            verificado = EXCLUDED.verificado,
                            evidencia = EXCLUDED.evidencia,
                            verificado_en = EXCLUDED.verificado_en,
                            fuente = EXCLUDED.fuente,
                            osm_id = EXCLUDED.osm_id,
                            nota = EXCLUDED.nota,
                            geom = EXCLUDED.geom,
                            grupo_id = EXCLUDED.grupo_id
                        """
                    ),
                    {**ctx, "tipo_id": tipo_id, "sede_id": sede_id},
                )

            counts[layer] += 1
            codes_by_layer[layer].append(codigo)

        pruned_by_layer: dict[str, int] = {}
        if prune_stale:
            for tbl in ("area", "edificio", "punto_interes", "via"):
                active_codes = codes_by_layer[tbl]
                if active_codes:
                    res = conn.execute(
                        text(
                            f"DELETE FROM {tbl} "
                            "WHERE grupo_id = 18 AND NOT (codigo = ANY(:codes))"
                        ),
                        {"codes": active_codes},
                    )
                else:
                    res = conn.execute(
                        text(f"DELETE FROM {tbl} WHERE grupo_id = 18")
                    )
                pruned_by_layer[tbl] = int(res.rowcount or 0)

        detalle = {
            "by_layer": dict(counts),
            "codes_by_layer": codes_by_layer,
            "pruned_by_layer": pruned_by_layer,
            "source_rows": len(data.get("features", [])),
        }
        conn.execute(
            text(
                """
                INSERT INTO carga (archivo, sha256, capa, filas, estado, detalle)
                VALUES (:archivo, :sha256, 'all', :filas, 'ok', CAST(:detalle AS jsonb))
                """
            ),
            {
                "archivo": str(source_path),
                "sha256": digest(source_path),
                "filas": len(data.get("features", [])),
                "detalle": json.dumps(detalle, ensure_ascii=False),
            },
        )

    return {
        "mode": "execute",
        "transaction": "committed",
        "rows": sum(counts.values()),
        "by_layer": dict(counts),
        "codes_by_layer": codes_by_layer,
        "pruned_by_layer": pruned_by_layer,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Preflight dry-run e importación transaccional al esquema propio SIG Deportivo UAGRM."
    )
    p.add_argument(
        "--input",
        type=Path,
        default=PROCESSED_DIR / "transformed_confirmed.geojson",
    )
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()

    target_input = a.input
    if not target_input.exists() and target_input == PROCESSED_DIR / "transformed_confirmed.geojson":
        target_input = PROCESSED_DIR / "transformed_pending.geojson"

    data = read(target_input)
    if a.execute:
        result = execute(
            data,
            source_path=target_input,
            allow_write=os.environ.get("SIG_ALLOW_DB_WRITE") == "1",
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        report = dry_run(data)
        report["input"] = str(target_input)
        report["blocker"] = (
            "La escritura requiere autorización explícita (SIG_ALLOW_DB_WRITE=1), "
            "DATABASE_URL y esquema propio instalado. El dry-run no abre conexión."
        )
        write(PROCESSED_DIR / "import_dry_run.json", report)
        print(
            json.dumps(
                {
                    "mode": report["mode"],
                    "input": str(target_input),
                    "rows": report["rows"],
                    "by_layer": report["by_layer"],
                    "eligible": report["eligible"],
                    "error_count": report["error_count"],
                    "blocker": report["blocker"],
                },
                ensure_ascii=False,
            )
        )

import json
from datetime import date
from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from app.core.config import settings
from app.core.database import REQUIRED_SCHEMA_TABLES, engine, get_db, get_optional_db
from app.main import app


class FakeResult:
    def __init__(self, rows=None, scalar_val=None):
        self._rows = rows or []
        self._scalar = scalar_val

    def scalar(self):
        return self._scalar

    def fetchall(self):
        return self._rows

    def mappings(self):
        return self

    def all(self):
        return self._rows

    def first(self):
        return self._rows[0] if self._rows else None


class PendingSchemaSession:
    def execute(self, statement, params=None):
        sql = str(statement)
        if "SELECT 1 FROM pg_extension" in sql:
            return FakeResult(scalar_val=None)
        if "information_schema.tables" in sql:
            return FakeResult(rows=[])
        return FakeResult(scalar_val=1)


class ReadySchemaSession:
    def __init__(self):
        self.calls = []

    def execute(self, statement, params=None):
        sql = str(statement)
        self.calls.append((sql, params or {}))
        if "SELECT 1 FROM pg_extension" in sql:
            return FakeResult(scalar_val=1)
        if "information_schema.tables" in sql:
            return FakeResult(rows=[(t,) for t in REQUIRED_SCHEMA_TABLES])
        if "FROM public.area a" in sql:
            if "WHERE a.codigo = :codigo" in sql:
                if (params or {}).get("codigo") == "NO-EXISTE":
                    return FakeResult(rows=[])
            return FakeResult(
                rows=[
                    {
                        "id": 1,
                        "codigo": "CU-CANCHA01",
                        "nombre": "Cancha Fixture",
                        "sede": "CU",
                        "sede_nombre": "Ciudad Universitaria",
                        "tipo": "CANCHA_FUTBOL",
                        "tipo_nombre": "Cancha de fútbol",
                        "categoria": "deportivo",
                        "color": "#1A7F37",
                        "icono": "soccer",
                        "material": "cesped_natural",
                        "capacidad": None,
                        "acceso": "publico",
                        "nota": None,
                        "area_m2": 5400.25,
                        "deportes": "FUTBOL,FUTBOL_SALA",
                        "verificado_en": date(2026, 12, 2),
                        "grupo_id": 18,
                        "geom_json": json.dumps(
                            {
                                "type": "MultiPolygon",
                                "coordinates": [
                                    [
                                        [
                                            [-63.195, -17.775],
                                            [-63.194, -17.775],
                                            [-63.194, -17.774],
                                            [-63.195, -17.774],
                                            [-63.195, -17.775],
                                        ]
                                    ]
                                ],
                            }
                        ),
                    }
                ]
            )
        if "FROM public.edificio e" in sql:
            return FakeResult(
                rows=[
                    {
                        "codigo": "CU-COL01",
                        "nombre": "Coliseo Fixture",
                        "alias": ["Coliseo"],
                        "sede": "CU",
                        "sede_nombre": "Ciudad Universitaria",
                        "uso": "deportivo",
                        "pisos": 2,
                        "ascensor": False,
                        "descripcion": "Coliseo techado",
                        "area_m2": 1800.0,
                        "grupo_id": 18,
                        "geom_json": json.dumps(
                            {
                                "type": "MultiPolygon",
                                "coordinates": [
                                    [
                                        [
                                            [-63.196, -17.775],
                                            [-63.1955, -17.775],
                                            [-63.1955, -17.7745],
                                            [-63.196, -17.7745],
                                            [-63.196, -17.775],
                                        ]
                                    ]
                                ],
                            }
                        ),
                    }
                ]
            )
        if "FROM public.punto_interes p" in sql:
            return FakeResult(
                rows=[
                    {
                        "codigo": "CU-ENT01",
                        "nombre": "Acceso Principal",
                        "sede": "CU",
                        "sede_nombre": "Ciudad Universitaria",
                        "tipo": "ENTRADA",
                        "tipo_nombre": "Entrada",
                        "categoria": "acceso",
                        "color": "#24292F",
                        "icono": "door",
                        "piso": 0,
                        "accesible": True,
                        "nota": "Acceso peatonal",
                        "verificado_en": date(2026, 12, 2),
                        "grupo_id": 18,
                        "geom_json": json.dumps(
                            {"type": "Point", "coordinates": [-63.195, -17.7745]}
                        ),
                    }
                ]
            )
        if "FROM public.via v" in sql:
            return FakeResult(
                rows=[
                    {
                        "codigo": "CU-V001",
                        "nombre": "Sendero Deportivo",
                        "sede": "CU",
                        "sede_nombre": "Ciudad Universitaria",
                        "tipo": "SENDERO",
                        "tipo_nombre": "Sendero",
                        "categoria": "peatonal",
                        "color": "#A0522D",
                        "icono": "route",
                        "superficie": "pavimento",
                        "techado": False,
                        "accesible": True,
                        "longitud_m": 120.5,
                        "verificado_en": date(2026, 12, 2),
                        "grupo_id": 18,
                        "geom_json": json.dumps(
                            {
                                "type": "LineString",
                                "coordinates": [[-63.195, -17.7745], [-63.194, -17.7745]],
                            }
                        ),
                    }
                ]
            )
        if "FROM public.sede" in sql:
            return FakeResult(
                rows=[
                    {
                        "codigo": "CU",
                        "nombre": "Ciudad Universitaria",
                        "tipo": "campus",
                        "municipio": "Santa Cruz de la Sierra",
                        "direccion": None,
                        "area_m2": None,
                    }
                ]
            )
        if "FROM public.tipo_area" in sql:
            return FakeResult(
                rows=[
                    {
                        "codigo": "CANCHA_FUTBOL",
                        "nombre": "Cancha de fútbol",
                        "categoria": "deportivo",
                        "color": "#1A7F37",
                        "icono": "soccer",
                        "orden": 1,
                        "descripcion": None,
                    }
                ]
            )
        if "FROM public.tipo_punto" in sql:
            return FakeResult(
                rows=[
                    {
                        "codigo": "ENTRADA",
                        "nombre": "Entrada",
                        "categoria": "acceso",
                        "color": "#24292F",
                        "icono": "door",
                        "orden": 1,
                        "descripcion": None,
                    }
                ]
            )
        if "FROM public.tipo_via" in sql:
            return FakeResult(
                rows=[
                    {
                        "codigo": "SENDERO",
                        "nombre": "Sendero",
                        "categoria": "peatonal",
                        "color": "#A0522D",
                        "icono": "route",
                        "orden": 1,
                        "descripcion": None,
                    }
                ]
            )
        return FakeResult(scalar_val=1)


def test_health_and_unconfigured():
    settings.database_url = SecretStr("")
    engine.cache_clear()
    with TestClient(app) as c:
        assert c.get("/api/health").status_code == 200
        assert c.get("/api/health/db").json()["detail"]["code"] == "DB_NOT_CONFIGURED"
        for route in [
            "/areas",
            "/areas/TEST",
            "/edificios",
            "/puntos-interes",
            "/vias",
            "/sedes",
            "/catalogos",
            "/leyenda",
            "/mapa/geojson",
        ]:
            assert c.get("/api" + route).status_code == 503


def test_read_only():
    for route in app.routes:
        assert not (
            set(getattr(route, "methods", [])) & {"POST", "PUT", "PATCH", "DELETE"}
        )


def test_filters():
    from pydantic import ValidationError
    from app.modules.infrastructure.schemas import Filters

    for bbox in ["1,2", "nan,0,1,1", "5,2,1,4", "-181,0,1,2"]:
        with pytest.raises(ValidationError):
            Filters(bbox=bbox)
    assert Filters(bbox="-64,-18,-63,-17").bbox == "-64,-18,-63,-17"


def test_invalid_configuration_redacted():
    settings.database_url = SecretStr("invalid-secret-password")
    engine.cache_clear()
    with TestClient(app) as c:
        r = c.get("/api/health/db")
        assert r.status_code == 503
        assert "invalid-secret-password" not in r.text
    settings.database_url = SecretStr("")
    engine.cache_clear()


def test_routes_validation_and_schema_pending():
    app.dependency_overrides[get_db] = lambda: PendingSchemaSession()
    app.dependency_overrides[get_optional_db] = lambda: PendingSchemaSession()
    try:
        with TestClient(app) as c:
            db_r = c.get("/api/health/db")
            assert db_r.status_code == 200
            assert db_r.json()["schema"] == "pending"
            assert db_r.json()["postgis"] is False
            assert len(db_r.json()["missing_tables"]) == len(REQUIRED_SCHEMA_TABLES)

            assert c.get("/api/areas?bbox=nan,0,1,1").status_code == 422
            assert c.get("/api/areas?sede=DROP;TABLE").status_code == 422
            assert c.get("/api/areas/bad_code").status_code == 422
            assert c.get("/api/puntos-interes?bbox=bad").status_code == 422
            assert c.get("/api/vias?tipo=bad;sql").status_code == 422

            for route in [
                "/areas?bbox=-64,-18,-63,-17",
                "/areas/CU-CANCHA01",
                "/edificios",
                "/puntos-interes",
                "/vias",
                "/sedes",
                "/catalogos",
                "/leyenda",
                "/mapa/geojson",
            ]:
                resp = c.get("/api" + route)
                assert resp.status_code == 503
                assert resp.json()["detail"]["code"] == "SCHEMA_PENDING"
            assert c.get("/docs").status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_ready_schema_geojson_and_catalogs():
    session = ReadySchemaSession()
    app.dependency_overrides[get_db] = lambda: session
    app.dependency_overrides[get_optional_db] = lambda: session
    try:
        with TestClient(app) as c:
            assert c.get("/api/health/db").json()["schema"] == "ready"

            r_areas = c.get("/api/areas?q=Cancha&sede=CU&tipo=CANCHA_FUTBOL&bbox=-63.20,-17.78,-63.19,-17.77")
            assert r_areas.status_code == 200
            body_areas = r_areas.json()
            assert body_areas["type"] == "FeatureCollection"
            assert body_areas["features"][0]["properties"]["codigo"] == "CU-CANCHA01"
            assert body_areas["features"][0]["properties"]["area_m2"] == 5400.25
            assert body_areas["features"][0]["properties"]["sports"] == [
                "soccer",
                "futsal",
            ]

            r_sport = c.get("/api/areas?deporte=futsal")
            assert r_sport.status_code == 200
            assert any(
                call_params.get("deporte") == "FUTBOL_SALA"
                for sql, call_params in session.calls
                if "FROM public.area a" in sql
            )
            assert c.get("/api/areas?deporte=bad;sql").status_code == 422

            r_one = c.get("/api/areas/CU-CANCHA01")
            assert r_one.status_code == 200
            assert r_one.json()["id"] == "CU-CANCHA01"

            r_404 = c.get("/api/areas/NO-EXISTE")
            assert r_404.status_code == 404

            r_ed = c.get("/api/edificios")
            assert r_ed.status_code == 200
            assert r_ed.json()["features"][0]["properties"]["uso"] == "deportivo"

            r_pt = c.get("/api/puntos-interes")
            assert r_pt.status_code == 200
            assert r_pt.json()["features"][0]["geometry"]["type"] == "Point"

            r_via = c.get("/api/vias")
            assert r_via.status_code == 200
            assert r_via.json()["features"][0]["geometry"]["type"] == "LineString"

            assert c.get("/api/sedes").json()["items"][0]["codigo"] == "CU"
            assert "tipo_area" in c.get("/api/catalogos").json()
            assert len(c.get("/api/leyenda").json()["items"]) >= 4

            bundle = c.get("/api/mapa/geojson").json()
            assert bundle["mode"] == "postgis"
            assert set(bundle["layers"].keys()) == {"areas", "edificios", "puntos_interes", "vias"}
            assert "candidatos_pendientes" not in bundle["layers"]
            assert len(bundle["sedes"]) == 1
            assert len(bundle["leyenda"]) >= 4
    finally:
        app.dependency_overrides.clear()


def test_local_geojson_mode_separation_filters_and_missing_files(tmp_path):
    prev_source = settings.data_source
    prev_env = settings.app_env
    prev_dir = settings.gis_data_dir
    try:
        settings.data_source = "geojson"
        settings.app_env = "development"

        # 1) Missing files must return controlled 503 GIS_FILES_MISSING
        empty_dir = tmp_path / "empty_gis"
        empty_dir.mkdir()
        settings.gis_data_dir = str(empty_dir)
        with TestClient(app) as c:
            r = c.get("/api/mapa/geojson")
            assert r.status_code == 503
            assert r.json()["detail"]["code"] == "GIS_FILES_MISSING"

        # 2) Valid GIS derived files: 1 confirmed area, 1 pending candidate, 1 discarded candidate, 1 boundary
        gis_dir = tmp_path / "gis_data"
        (gis_dir / "processed").mkdir(parents=True)
        (gis_dir / "review/qgis_work").mkdir(parents=True)
        (gis_dir / "raw/boundaries").mkdir(parents=True)

        (gis_dir / "processed/transformed_confirmed.geojson").write_text(
            json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "id": "survey/CU-CANCHA01",
                            "properties": {
                                "@id": "survey/CU-CANCHA01",
                                "_review": {
                                    "status": "confirmado",
                                    "entity_type": "area",
                                    "codigo": "CU-CANCHA01",
                                    "evidence": "Acta fixture",
                                    "verified_at": "2026-12-02",
                                    "source_type": "manual_survey",
                                },
                                "_normalized": {
                                    "entity_type": "area",
                                    "codigo": "CU-CANCHA01",
                                    "nombre": "Cancha Confirmada",
                                    "sede": "CU",
                                    "tipo_propuesto": "CANCHA_FUTBOL",
                                    "material": "cesped_natural",
                                    "acceso": "publico",
                                    "area_m2": 5000.0,
                                    "sports": ["soccer", "futsal"],
                                    "grupo_id": 18,
                                },
                            },
                            "geometry": {
                                "type": "MultiPolygon",
                                "coordinates": [
                                    [[[-63.195, -17.775], [-63.194, -17.775], [-63.194, -17.774], [-63.195, -17.774], [-63.195, -17.775]]]
                                ],
                            },
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        (gis_dir / "review/review_manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "reviews": {
                        "way/999": {"status": "descartado", "notes": "Privada"},
                    },
                }
            ),
            encoding="utf-8",
        )
        (gis_dir / "review/qgis_work/spatial_candidates_work.geojson").write_text(
            json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "id": "way/111",
                            "properties": {
                                "osm_id": "way/111",
                                "name": "Cancha Pendiente OSM",
                                "leisure": "pitch",
                                "sport": "soccer",
                                "spatial_rel": "contenido",
                                "distance_m": 0.0,
                                "boundary_ref": "Ciudadela Universitaria UAGRM",
                                "review_status": "pendiente",
                            },
                            "geometry": {
                                "type": "Polygon",
                                "coordinates": [[[-63.196, -17.776], [-63.1955, -17.776], [-63.1955, -17.7755], [-63.196, -17.7755], [-63.196, -17.776]]],
                            },
                        },
                        {
                            "type": "Feature",
                            "id": "way/999",
                            "properties": {
                                "osm_id": "way/999",
                                "name": "Piscina Descartada",
                                "leisure": "swimming_pool",
                                "spatial_rel": "cercano",
                                "distance_m": 45.0,
                                "boundary_ref": "Ciudadela Universitaria UAGRM",
                                "review_status": "pendiente",
                            },
                            "geometry": {
                                "type": "Polygon",
                                "coordinates": [[[-63.197, -17.776], [-63.1965, -17.776], [-63.1965, -17.7755], [-63.197, -17.7755], [-63.197, -17.776]]],
                            },
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )
        (gis_dir / "raw/boundaries/limites_universitarios_osm_raw.geojson").write_text(
            json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "id": "way/326801503",
                            "properties": {"@id": "way/326801503", "name": "Ciudadela Universitaria UAGRM"},
                            "geometry": {
                                "type": "Polygon",
                                "coordinates": [[[-63.199, -17.779], [-63.192, -17.779], [-63.192, -17.772], [-63.199, -17.772], [-63.199, -17.779]]],
                            },
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        settings.gis_data_dir = str(gis_dir)
        with TestClient(app) as c:
            assert c.get("/api/health").json()["data_source"] == "geojson"

            # Official /api/areas returns ONLY confirmed (never pending or discarded)
            r_areas = c.get("/api/areas")
            assert r_areas.status_code == 200
            assert [f["properties"]["codigo"] for f in r_areas.json()["features"]] == ["CU-CANCHA01"]

            r_sport = c.get("/api/areas?deporte=futsal")
            assert [f["properties"]["codigo"] for f in r_sport.json()["features"]] == ["CU-CANCHA01"]
            assert c.get("/api/areas?deporte=basketball").json()["features"] == []

            # Bundle differentiates confirmed, pending candidates (excluding discarded), and boundaries
            bundle = c.get("/api/mapa/geojson").json()
            assert bundle["mode"] == "local_geojson"
            assert bundle["counts"]["confirmed"] == 1
            assert bundle["counts"]["pending_candidates"] == 1
            assert bundle["counts"]["discarded_excluded"] == 1
            assert bundle["counts"]["boundaries"] == 1
            cand_ids = [f["properties"]["osm_id"] for f in bundle["layers"]["candidatos_pendientes"]["features"]]
            assert cand_ids == ["way/111"]  # way/999 excluded!

            # Text filter works in local mode (including bilingual Spanish/English and OSM IDs)
            filtered = c.get("/api/mapa/geojson?q=Pendiente").json()
            assert len(filtered["layers"]["areas"]["features"]) == 0
            assert len(filtered["layers"]["candidatos_pendientes"]["features"]) == 1
            filtered_es = c.get("/api/mapa/geojson?q=fútbol").json()
            assert len(filtered_es["layers"]["candidatos_pendientes"]["features"]) == 1
            filtered_id = c.get("/api/mapa/geojson?q=111").json()
            assert len(filtered_id["layers"]["candidatos_pendientes"]["features"]) == 1

            # Descriptive label & null area check for points
            cand_props = bundle["layers"]["candidatos_pendientes"]["features"][0]["properties"]
            assert cand_props["es_nombre_oficial"] is False
            assert cand_props["osm_url"] == "https://www.openstreetmap.org/way/111"

            # 3) Local geojson mode MUST be forbidden in production!
            settings.app_env = "production"
            r_prod = c.get("/api/mapa/geojson")
            assert r_prod.status_code == 503
            assert r_prod.json()["detail"]["code"] == "LOCAL_MODE_FORBIDDEN_IN_PROD"
            assert c.get("/api/areas").status_code == 503
    finally:
        settings.data_source = prev_source
        settings.app_env = prev_env
        settings.gis_data_dir = prev_dir

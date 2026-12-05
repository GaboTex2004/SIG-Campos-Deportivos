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


def test_local_geojson_distinguishes_manual_digitization_from_osm_and_filters_boundaries(tmp_path):
    prev_source = settings.data_source
    prev_env = settings.app_env
    prev_dir = settings.gis_data_dir
    try:
        settings.data_source = "geojson"
        settings.app_env = "development"

        gis_dir = tmp_path / "gis_sources"
        (gis_dir / "processed").mkdir(parents=True)
        (gis_dir / "review/qgis_work").mkdir(parents=True)
        (gis_dir / "review/digitized").mkdir(parents=True)
        (gis_dir / "raw/boundaries").mkdir(parents=True)

        poly_coords = [
            [
                [
                    [-63.1987, -17.7745],
                    [-63.1979, -17.7745],
                    [-63.1979, -17.7735],
                    [-63.1987, -17.7735],
                    [-63.1987, -17.7745],
                ]
            ]
        ]

        (gis_dir / "review/review_manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "reviews": {
                        "survey/CU-ESTADIO01": {
                            "record_id": "survey/CU-ESTADIO01",
                            "source_type": "manual_survey",
                            "osm_origin": "node/4062511758",
                            "status": "pendiente",
                            "entity_type": "area",
                            "codigo": "CU-ESTADIO01",
                            "nombre": "Cancha de Fútbol Estadio Universitario",
                            "sede": "CU",
                            "tipo": "ESTADIO",
                            "sports": ["soccer"],
                            "notes": "Digitalizado en Google Earth Pro",
                            "grupo_id": 18,
                        },
                        "survey/CU-GIM01": {
                            "record_id": "survey/CU-GIM01",
                            "source_type": "manual_survey",
                            "osm_origin": None,
                            "status": "pendiente",
                            "entity_type": "edificio",
                            "codigo": "CU-GIM01",
                            "nombre": "Gimnasio Universitario",
                            "sede": "CU",
                            "tipo": None,
                            "uso": "deportivo",
                            "sports": ["fitness"],
                            "grupo_id": 18,
                        },
                    },
                }
            ),
            encoding="utf-8",
        )
        (gis_dir / "processed/candidates.geojson").write_text(
            json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "id": "survey/CU-ESTADIO01",
                            "properties": {
                                "@id": "survey/CU-ESTADIO01",
                                "name": "Cancha de Fútbol Estadio Universitario",
                                "_review": {
                                    "status": "pendiente",
                                    "source_type": "manual_survey",
                                    "entity_type": "area",
                                    "codigo": "CU-ESTADIO01",
                                    "nombre": "Cancha de Fútbol Estadio Universitario",
                                    "sede": "CU",
                                    "tipo": "ESTADIO",
                                    "sports": ["soccer"],
                                },
                            },
                            "geometry": {"type": "MultiPolygon", "coordinates": poly_coords},
                        },
                        {
                            "type": "Feature",
                            "id": "survey/CU-GIM01",
                            "properties": {
                                "@id": "survey/CU-GIM01",
                                "name": "Gimnasio Universitario",
                                "_review": {
                                    "status": "pendiente",
                                    "source_type": "manual_survey",
                                    "entity_type": "edificio",
                                    "codigo": "CU-GIM01",
                                    "nombre": "Gimnasio Universitario",
                                    "sede": "CU",
                                    "uso": "deportivo",
                                    "sports": ["fitness"],
                                },
                            },
                            "geometry": {"type": "MultiPolygon", "coordinates": poly_coords},
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )
        (gis_dir / "processed/transformed_pending.geojson").write_text(
            json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "id": "survey/CU-ESTADIO01",
                            "properties": {
                                "@id": "survey/CU-ESTADIO01",
                                "_normalized": {
                                    "area_m2_preliminar": 8915.29,
                                    "area_metodo_preliminar": "EPSG:32720",
                                },
                            },
                            "geometry": {"type": "MultiPolygon", "coordinates": poly_coords},
                        },
                        {
                            "type": "Feature",
                            "id": "survey/CU-GIM01",
                            "properties": {
                                "@id": "survey/CU-GIM01",
                                "_normalized": {
                                    "area_m2_preliminar": 692.85,
                                    "area_metodo_preliminar": "EPSG:32720",
                                },
                            },
                            "geometry": {"type": "MultiPolygon", "coordinates": poly_coords},
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )
        (gis_dir / "review/digitized/osm_reconciliation_report.json").write_text(
            json.dumps(
                {
                    "records": [
                        {
                            "codigo": "CU-ESTADIO01",
                            "best_match": {
                                "osm_id": "way/250692718",
                                "relationship": "coincide",
                            },
                        }
                    ]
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
                            "id": "way/250692718",
                            "properties": {
                                "osm_id": "way/250692718",
                                "leisure": "pitch",
                                "sport": "soccer",
                                "area_m2_preliminar": 7122.07,
                                "spatial_rel": "contenido",
                                "distance_m": 0.0,
                                "boundary_ref": "Ciudadela Universitaria UAGRM",
                            },
                            "geometry": {"type": "Polygon", "coordinates": poly_coords[0]},
                        },
                        {
                            "type": "Feature",
                            "id": "node/4062511758",
                            "properties": {
                                "osm_id": "node/4062511758",
                                "name": "Estadio Universitario",
                                "leisure": "stadium",
                                "sport": "multi",
                                "area_m2_preliminar": None,
                                "spatial_rel": "contenido",
                                "distance_m": 0.0,
                                "boundary_ref": "Ciudadela Universitaria UAGRM",
                            },
                            "geometry": {"type": "Point", "coordinates": [-63.1983, -17.774]},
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
                            "geometry": {"type": "Polygon", "coordinates": poly_coords[0]},
                        },
                        {
                            "type": "Feature",
                            "id": "way/165843591",
                            "properties": {"@id": "way/165843591", "name": "Campus Universitario UAGRM"},
                            "geometry": {"type": "Polygon", "coordinates": poly_coords[0]},
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )

        settings.gis_data_dir = str(gis_dir)
        with TestClient(app) as c:
            bundle = c.get("/api/mapa/geojson").json()
            assert not bundle["warning"].startswith("MODO DE TRABAJO LOCAL")
            assert bundle["counts"]["osm_candidates"] == 2
            assert bundle["counts"]["manual_digitized"] == 2
            assert bundle["counts"]["reconciled_unique"] == 2

            by_code = {
                f["properties"]["codigo"]: f["properties"]
                for f in bundle["layers"]["candidatos_pendientes"]["features"]
            }
            estadio = by_code["CU-ESTADIO01"]
            assert estadio["origen_datos"] == "digitalizacion_manual"
            assert estadio["sede"] == "CU"
            assert estadio["categoria"] == "ESTADIO"
            assert estadio["area_m2_preliminar"] == 8915.29
            assert estadio["osm_id"] is None
            assert estadio["osm_url"] is None
            assert set(estadio["osm_refs"]) == {"node/4062511758", "way/250692718"}
            assert "OpenStreetMap" not in estadio["procedencia"]

            gim = by_code["CU-GIM01"]
            assert gim["categoria"] == "EDIFICIO_DEPORTIVO"
            assert gim["entity_type"] == "edificio"
            assert gim["area_m2_preliminar"] == 692.85

            # Reconciled filter excludes duplicate overlapping OSM records
            rec_bundle = c.get("/api/mapa/geojson?fuente=conciliado").json()
            assert [
                f["properties"]["codigo"]
                for f in rec_bundle["layers"]["candidatos_pendientes"]["features"]
            ] == ["CU-ESTADIO01", "CU-GIM01"]

            # OSM-only filter keeps both OSM source records separable
            osm_bundle = c.get("/api/mapa/geojson?fuente=osm").json()
            assert {
                f["properties"]["osm_id"]
                for f in osm_bundle["layers"]["candidatos_pendientes"]["features"]
            } == {"way/250692718", "node/4062511758"}

            # Sede filter isolates boundaries strictly to CU (excludes CAMPUS)
            cu_bundle = c.get("/api/mapa/geojson?sede=CU").json()
            assert cu_bundle["counts"]["boundaries"] == 1
            assert [
                b["properties"]["sede"]
                for b in cu_bundle["layers"]["limites_candidatos"]["features"]
            ] == ["CU"]
    finally:
        settings.data_source = prev_source
        settings.app_env = prev_env
        settings.gis_data_dir = prev_dir


def test_arcgis_package_endpoints_preliminar_definitivo_and_prod_guard(tmp_path):
    import zipfile

    prev_env = settings.app_env
    prev_cart = settings.gis_cartography_dir
    prev_data = settings.gis_data_dir
    try:
        cart_dir = tmp_path / "cartography"
        data_dir = tmp_path / "gis_data"
        (cart_dir / "preliminar").mkdir(parents=True)
        (cart_dir / "exports").mkdir(parents=True)
        data_dir.mkdir(parents=True)
        settings.gis_cartography_dir = str(cart_dir)
        settings.gis_data_dir = str(data_dir)
        settings.app_env = "development"

        # 1) Create preliminary conciliado and osm ZIPs + provenance
        concil_zip = cart_dir / "preliminar/paquete_arcgis_preliminar_uagrm_g18.zip"
        with zipfile.ZipFile(concil_zip, "w") as zf:
            zf.writestr("LEEME_PRELIMINAR.txt", "preliminar conciliado")
        osm_zip = cart_dir / "preliminar/paquete_arcgis_osm_only_preliminar_uagrm_g18.zip"
        with zipfile.ZipFile(osm_zip, "w") as zf:
            zf.writestr("LEEME_PRELIMINAR.txt", "preliminar osm")
        (cart_dir / "preliminar/preliminar_provenance.json").write_text(
            json.dumps(
                {
                    "status": "PRELIMINAR_NO_CONFIRMADO",
                    "generated_at": "2026-12-05T04:00:00Z",
                    "counts": {
                        "reconciled_unique_total": 30,
                        "areas_preliminar": 28,
                        "edificios_preliminar": 2,
                        "limites_universitarios_ref": 3,
                        "areas_osm_only_preliminar": 25,
                        "confirmed": 0,
                    },
                }
            ),
            encoding="utf-8",
        )

        with TestClient(app) as c:
            info = c.get("/api/cartografia/paquete-arcgis/info").json()
            assert info["available"] is True
            assert info["status"] == "preliminar"
            assert info["variants"] == ["conciliado", "osm"]
            assert info["filename"] == "paquete_arcgis_preliminar_uagrm_g18.zip"
            assert info["counts"]["reconciled_unique_total"] == 30

            resp_zip = c.get("/api/cartografia/paquete-arcgis.zip")
            assert resp_zip.status_code == 200
            assert resp_zip.headers["content-type"] == "application/zip"
            assert resp_zip.headers["x-sig-package-status"] == "preliminar"
            assert resp_zip.headers["x-sig-package-variant"] == "conciliado"
            assert resp_zip.content[:2] == b"PK"

            resp_osm = c.get("/api/cartografia/paquete-arcgis.zip?variant=osm")
            assert resp_osm.status_code == 200
            assert resp_osm.headers["x-sig-package-variant"] == "osm"

            # Production must refuse preliminary package when no definitive export exists
            settings.app_env = "production"
            prod_info = c.get("/api/cartografia/paquete-arcgis/info").json()
            assert prod_info["available"] is False
            assert prod_info["status"] == "no_disponible_en_produccion"
            prod_zip = c.get("/api/cartografia/paquete-arcgis.zip")
            assert prod_zip.status_code == 503
            assert prod_zip.json()["detail"]["code"] == "LOCAL_MODE_FORBIDDEN_IN_PROD"

            # Once confirmed definitive package exists, BOTH prod and dev serve it as definitivo
            def_zip = cart_dir / "exports/paquete_arcgis_definitivo_uagrm_g18.zip"
            with zipfile.ZipFile(def_zip, "w") as zf:
                zf.writestr("export_provenance.json", '{"confirmed_total": 2}')
            (cart_dir / "exports/export_provenance.json").write_text(
                json.dumps(
                    {
                        "generated_at": "2026-12-05T05:00:00Z",
                        "counts_by_layer": {"area": 2, "edificio": 0, "punto_interes": 0, "via": 0},
                        "confirmed_total": 2,
                    }
                ),
                encoding="utf-8",
            )
            def_info = c.get("/api/cartografia/paquete-arcgis/info").json()
            assert def_info["available"] is True
            assert def_info["status"] == "definitivo"
            def_resp = c.get("/api/cartografia/paquete-arcgis.zip")
            assert def_resp.status_code == 200
            assert def_resp.headers["x-sig-package-status"] == "definitivo"
    finally:
        settings.app_env = prev_env
        settings.gis_cartography_dir = prev_cart
        settings.gis_data_dir = prev_data


def test_local_geojson_reads_canonical_source_directly(tmp_path):
    prev_source = settings.data_source
    prev_env = settings.app_env
    prev_dir = settings.gis_data_dir
    try:
        settings.data_source = "geojson"
        settings.app_env = "development"
        gis_dir = tmp_path / "gis_canonical"
        (gis_dir / "processed").mkdir(parents=True)
        (gis_dir / "canonical").mkdir(parents=True)

        poly = [[[-63.195, -17.775], [-63.194, -17.775], [-63.194, -17.774], [-63.195, -17.774], [-63.195, -17.775]]]
        (gis_dir / "processed/transformed_confirmed.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": []}),
            encoding="utf-8",
        )
        (gis_dir / "canonical/canonical_origin_records.geojson").write_text(
            json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "id": "survey/CU-ESTADIO01",
                            "properties": {
                                "layer": "candidato_pendiente",
                                "entity_type": "area",
                                "estado_verificacion": "pendiente",
                                "es_nombre_oficial": False,
                                "codigo": "CU-ESTADIO01",
                                "record_id": "survey/CU-ESTADIO01",
                                "osm_id": None,
                                "osm_url": None,
                                "osm_refs": ["way/250692718"],
                                "origen_datos": "digitalizacion_manual",
                                "reconciliado_unico": True,
                                "nombre": "Cancha de Fútbol Estadio Universitario",
                                "sede": "CU",
                                "sede_nombre": "Ciudadela Universitaria UAGRM",
                                "categoria": "ESTADIO",
                                "categoria_nombre": "Estadio",
                                "tipo": "ESTADIO",
                                "sports": ["soccer"],
                                "sports_es": ["fútbol"],
                                "area_m2_preliminar": 8922.33,
                            },
                            "geometry": {"type": "MultiPolygon", "coordinates": [poly]},
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        (gis_dir / "canonical/canonical_boundaries.geojson").write_text(
            json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "id": "way/326801503",
                            "properties": {
                                "layer": "limite_candidato",
                                "codigo": "CU",
                                "sede": "CU",
                                "nombre": "Ciudadela Universitaria UAGRM",
                                "osm_id": "way/326801503",
                                "es_oficial": False,
                                "estado_verificacion": "candidato_no_oficial",
                            },
                            "geometry": {"type": "MultiPolygon", "coordinates": [poly]},
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        settings.gis_data_dir = str(gis_dir)
        with TestClient(app) as c:
            bundle = c.get("/api/mapa/geojson?fuente=conciliado").json()
            feats = bundle["layers"]["candidatos_pendientes"]["features"]
            assert len(feats) == 1
            assert feats[0]["properties"]["codigo"] == "CU-ESTADIO01"
            assert feats[0]["properties"]["area_m2_preliminar"] == 8922.33
            bnds = bundle["layers"]["limites_candidatos"]["features"]
            assert len(bnds) == 1
            assert bnds[0]["properties"]["es_oficial"] is False
            assert len(bnds[0]["properties"]["bbox"]) == 4
    finally:
        settings.data_source = prev_source
        settings.app_env = prev_env
        settings.gis_data_dir = prev_dir


def test_arcgis_package_rejects_stale_definitive_zip_and_checks_variant(tmp_path):
    import hashlib
    import zipfile

    prev_env = settings.app_env
    prev_cart = settings.gis_cartography_dir
    prev_data = settings.gis_data_dir
    try:
        cart_dir = tmp_path / "cartography"
        data_dir = tmp_path / "gis_data"
        (cart_dir / "exports").mkdir(parents=True)
        (cart_dir / "preliminar").mkdir(parents=True)
        (data_dir / "review").mkdir(parents=True)
        (data_dir / "processed").mkdir(parents=True)

        settings.gis_cartography_dir = str(cart_dir)
        settings.gis_data_dir = str(data_dir)
        settings.app_env = "production"

        manifest_path = data_dir / "review/review_manifest.json"
        manifest_path.write_text('{"schema_version": 1, "reviews": {"survey/CU-01": {"status": "confirmado"}}}', encoding="utf-8")
        manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

        confirmed_feat = {
            "type": "Feature",
            "id": "survey/CU-01",
            "properties": {
                "@id": "survey/CU-01",
                "_review": {"status": "confirmado", "entity_type": "area", "evidence": "Acta", "verified_at": "2026-12-05"},
                "_normalized": {"codigo": "CU-01", "entity_type": "area"},
            },
            "geometry": {"type": "MultiPolygon", "coordinates": [[[[-63.195, -17.775], [-63.194, -17.775], [-63.194, -17.774], [-63.195, -17.774], [-63.195, -17.775]]]]},
        }
        conf_path = data_dir / "processed/transformed_confirmed.geojson"
        conf_path.write_text(json.dumps({"type": "FeatureCollection", "features": [confirmed_feat]}), encoding="utf-8")

        from app.modules.cartography.arcgis_package import _confirmed_fingerprint

        fp = _confirmed_fingerprint({"features": [confirmed_feat]})
        def_zip = cart_dir / "exports/paquete_arcgis_definitivo_uagrm_g18.zip"
        with zipfile.ZipFile(def_zip, "w") as zf:
            zf.writestr("areas.shp", "fake")
        (cart_dir / "exports/export_provenance.json").write_text(
            json.dumps(
                {
                    "status": "definitivo",
                    "dataset_variant": "conciliado",
                    "confirmed_total": 1,
                    "manifest_sha256": manifest_hash,
                    "confirmed_fingerprint_sha256": fp,
                    "counts_by_layer": {"area": 1},
                }
            ),
            encoding="utf-8",
        )
        # Also place an osm preliminary zip for dev fallback check
        with zipfile.ZipFile(cart_dir / "preliminar/paquete_arcgis_osm_only_preliminar_uagrm_g18.zip", "w") as zf:
            zf.writestr("areas_osm_only_preliminar.shp", "osm")

        with TestClient(app) as c:
            # 1) Valid definitive package matching manifest + confirmed fingerprint
            ok_info = c.get("/api/cartografia/paquete-arcgis/info").json()
            assert ok_info["available"] is True
            assert ok_info["status"] == "definitivo"
            assert c.get("/api/cartografia/paquete-arcgis.zip").status_code == 200

            # Requesting explicit variant=osm when definitive is combined must NOT silently serve combined in prod
            mismatch = c.get("/api/cartografia/paquete-arcgis.zip?variant=osm")
            assert mismatch.status_code == 503
            assert mismatch.json()["detail"]["code"] == "PACKAGE_VARIANT_MISMATCH"

            # 2) Mutating review_manifest.json invalidates the old definitive ZIP immediately!
            manifest_path.write_text('{"schema_version": 1, "reviews": {"survey/CU-01": {"status": "pendiente"}}}', encoding="utf-8")
            stale_info = c.get("/api/cartografia/paquete-arcgis/info").json()
            assert stale_info["available"] is False
            assert stale_info["status"] == "paquete_definitivo_obsoleto"
            stale_zip = c.get("/api/cartografia/paquete-arcgis.zip")
            assert stale_zip.status_code == 503
            assert stale_zip.json()["detail"]["code"] == "PACKAGE_STALE"

            # 3) Restore manifest hash, but empty transformed_confirmed.geojson -> still STALE!
            manifest_path.write_text('{"schema_version": 1, "reviews": {"survey/CU-01": {"status": "confirmado"}}}', encoding="utf-8")
            conf_path.write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
            assert c.get("/api/cartografia/paquete-arcgis/info").json()["status"] == "paquete_definitivo_obsoleto"
            assert c.get("/api/cartografia/paquete-arcgis.zip").status_code == 503

            # 4) In development, stale definitive is never served as definitivo (falls back to preliminar with warning)
            settings.app_env = "development"
            dev_info = c.get("/api/cartografia/paquete-arcgis/info").json()
            assert dev_info["status"] == "preliminar"
            assert "obsoleto" in (dev_info["warning"] or "").lower()
    finally:
        settings.app_env = prev_env
        settings.gis_cartography_dir = prev_cart
        settings.gis_data_dir = prev_data

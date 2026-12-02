from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.core.database import engine
from pydantic import SecretStr

def test_health_and_unconfigured():
    settings.database_url = SecretStr("")
    engine.cache_clear()
    with TestClient(app) as c:
        assert c.get("/api/health").status_code == 200
        assert c.get("/api/health/db").json()["detail"]["code"] == "DB_NOT_CONFIGURED"
        for route in ["/areas", "/areas/TEST", "/edificios", "/puntos-interes", "/vias", "/sedes", "/catalogos", "/leyenda", "/mapa/geojson"]:
            assert c.get("/api"+route).status_code == 503

def test_read_only():
    for route in app.routes:
        assert not (set(getattr(route, "methods", [])) & {"POST", "PUT", "PATCH", "DELETE"})

def test_filters():
    from app.modules.infrastructure.schemas import Filters
    from pydantic import ValidationError
    import pytest
    for bbox in ["1,2", "nan,0,1,1", "5,2,1,4", "-181,0,1,2"]:
        with pytest.raises(ValidationError): Filters(bbox=bbox)
    assert Filters(bbox="-64,-18,-63,-17").bbox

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
    from app.core.database import get_db
    class FakeSession:
        def execute(self, statement):
            assert str(statement) == "SELECT 1"
    app.dependency_overrides[get_db] = lambda: FakeSession()
    try:
        with TestClient(app) as c:
            assert c.get("/api/areas?bbox=nan,0,1,1").status_code == 422
            assert c.get("/api/areas?bbox=-64,-18,-63,-17").json()["detail"]["code"] == "SCHEMA_PENDING"
            assert c.get("/api/areas/bad_code").status_code == 422
            assert c.get("/docs").status_code == 200
    finally:
        app.dependency_overrides.clear()

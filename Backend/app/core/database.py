# Session lifecycle adapted from fastapi-with-postgis, MIT (see LICENSES).
from functools import lru_cache
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import is_production, settings, use_local_geojson
from app.core.errors import unavailable

REQUIRED_SCHEMA_TABLES = (
    "sede",
    "area",
    "edificio",
    "punto_interes",
    "via",
    "tipo_area",
    "tipo_punto",
    "tipo_via",
    "deporte",
    "area_deporte",
)


@lru_cache
def engine():
    raw = settings.database_url.get_secret_value()
    if not raw:
        unavailable("DB_NOT_CONFIGURED", "Base de datos no configurada.")
    try:
        url = make_url(raw)
        if url.get_backend_name() != "postgresql":
            raise ValueError()
        url = url.set(drivername="postgresql+psycopg")
        if is_production() or "sslmode" not in url.query:
            url = url.update_query_dict({"sslmode": "require"})
        return create_engine(
            url,
            pool_pre_ping=True,
            pool_size=2,
            max_overflow=1,
            pool_timeout=5,
            connect_args={
                "connect_timeout": 5,
                "options": "-c statement_timeout=5000 -c default_transaction_read_only=on",
            },
        )
    except (ValueError, SQLAlchemyError):
        unavailable("DB_CONFIGURATION_ERROR", "Configuración de base de datos inválida.")


def get_db():
    try:
        with Session(engine()) as session:
            yield session
    except SQLAlchemyError:
        unavailable("DB_UNAVAILABLE", "No se pudo conectar o consultar la base de datos.")


def get_optional_db():
    if use_local_geojson():
        yield None
        return
    yield from get_db()


def inspect_schema(db: Session, required_tables: tuple[str, ...] = REQUIRED_SCHEMA_TABLES) -> dict:
    db.execute(text("SELECT 1"))
    ext_res = db.execute(
        text("SELECT 1 FROM pg_extension WHERE extname = 'postgis' LIMIT 1")
    )
    has_postgis = bool(ext_res and ext_res.scalar())

    tbl_res = db.execute(
        text(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
        )
    )
    existing = {row[0] for row in tbl_res.fetchall()} if tbl_res else set()
    missing = [t for t in required_tables if t not in existing]
    return {
        "ready": bool(has_postgis and not missing),
        "postgis": has_postgis,
        "missing_tables": missing,
    }


def schema_pending(db: Session):
    db.execute(text("SELECT 1"))
    unavailable(
        "SCHEMA_PENDING",
        "Esquema propio pendiente de diseño e instalación. Consultas de datos deshabilitadas.",
    )


def require_schema(
    db: Session, required_tables: tuple[str, ...] = REQUIRED_SCHEMA_TABLES
):
    info = inspect_schema(db, required_tables)
    if not info["ready"]:
        unavailable(
            "SCHEMA_PENDING",
            "Esquema propio pendiente de instalación y validación en Supabase. Consultas de datos deshabilitadas.",
        )

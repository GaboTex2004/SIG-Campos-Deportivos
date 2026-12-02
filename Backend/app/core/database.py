# Session lifecycle adapted from fastapi-with-postgis, MIT (see LICENSES).
from functools import lru_cache
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import settings
from app.core.errors import unavailable

@lru_cache
def engine():
    raw = settings.database_url.get_secret_value()
    if not raw:
        unavailable("DB_NOT_CONFIGURED", "Base de datos no configurada.")
    try:
        url = make_url(raw)
        if url.get_backend_name() != "postgresql":
            raise ValueError()
        url = url.set(drivername="postgresql+psycopg").update_query_dict({"sslmode": "require"})
        return create_engine(url, pool_pre_ping=True, pool_size=2, max_overflow=1,
                             pool_timeout=5, connect_args={"connect_timeout": 5,
                             "options": "-c statement_timeout=5000 -c default_transaction_read_only=on"})
    except (ValueError, SQLAlchemyError):
        unavailable("DB_CONFIGURATION_ERROR", "Configuración de base de datos inválida.")

def get_db():
    try:
        with Session(engine()) as session:
            yield session
    except SQLAlchemyError:
        unavailable("DB_UNAVAILABLE", "No se pudo conectar o consultar la base de datos.")

def schema_pending(db: Session):
    db.execute(text("SELECT 1"))
    unavailable("SCHEMA_PENDING", "SQL común pendiente de recepción y validación. Consultas de datos deshabilitadas.")

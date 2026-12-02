from fastapi import FastAPI, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db, inspect_schema
from app.modules.infrastructure.router import router as infrastructure
from app.modules.cartography.router import router as cartography
from app.modules.catalogs.router import router as catalogs

app = FastAPI(
    title="SIG Deportivo UAGRM",
    version="0.2.0",
    description=(
        "API pública de solo lectura del SIG Deportivo UAGRM (Grupo 18 · INF442-SA). "
        "Las consultas de datos permanecen bloqueadas (503 SCHEMA_PENDING) hasta instalar y validar el SQL común oficial."
    ),
)
for router in (infrastructure, cartography, catalogs):
    app.include_router(router, prefix="/api")


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "code": "INVALID_PARAMETERS",
                "message": "Parámetros inválidos.",
            }
        },
    )


@app.get("/api/health", tags=["Estado"])
def health():
    return {
        "status": "ok",
        "service": "backend",
        "data_source": settings.data_source,
    }


@app.get("/api/health/db", tags=["Estado"])
def db_health(db: Session = Depends(get_db)):
    info = inspect_schema(db)
    return {
        "status": "ok",
        "schema": "ready" if info["ready"] else "pending",
        "postgis": info["postgis"],
        "missing_tables": info["missing_tables"],
    }

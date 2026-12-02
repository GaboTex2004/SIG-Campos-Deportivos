from fastapi import FastAPI, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.infrastructure.router import router as infrastructure
from app.modules.cartography.router import router as cartography
from app.modules.catalogs.router import router as catalogs

app = FastAPI(title="SIG Deportivo UAGRM", version="0.1.0",
              description="MVP público de lectura. Datos bloqueados hasta recibir el SQL común.")
for router in (infrastructure, cartography, catalogs):
    app.include_router(router, prefix="/api")

@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse(status_code=422, content={"detail": {"code": "INVALID_PARAMETERS", "message": "Parámetros inválidos."}})

@app.get("/api/health", tags=["Estado"])
def health():
    return {"status": "ok", "service": "backend"}

@app.get("/api/health/db", tags=["Estado"])
def db_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "schema": "pending"}

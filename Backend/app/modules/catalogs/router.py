from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db, schema_pending

router = APIRouter(tags=["Catálogos"])
@router.get("/sedes")
@router.get("/catalogos")
@router.get("/leyenda")
def catalogs(db: Session = Depends(get_db)):
    return schema_pending(db)

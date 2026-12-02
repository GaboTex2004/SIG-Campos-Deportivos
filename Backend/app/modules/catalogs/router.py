from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from .repository import list_catalogos, list_leyenda, list_sedes

router = APIRouter(tags=["Catálogos"])


@router.get("/sedes")
def sedes(db: Session = Depends(get_db)):
    return list_sedes(db)


@router.get("/catalogos")
def catalogos(db: Session = Depends(get_db)):
    return list_catalogos(db)


@router.get("/leyenda")
def leyenda(db: Session = Depends(get_db)):
    return list_leyenda(db)

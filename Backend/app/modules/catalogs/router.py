from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.config import use_local_geojson
from app.core.database import get_optional_db
from app.modules.cartography.local_geojson import (
    local_list_catalogos,
    local_list_leyenda,
    local_list_sedes,
)
from .repository import list_catalogos, list_leyenda, list_sedes

router = APIRouter(tags=["Catálogos"])


@router.get("/sedes")
def sedes(db: Session | None = Depends(get_optional_db)):
    if use_local_geojson():
        return local_list_sedes()
    return list_sedes(db)


@router.get("/catalogos")
def catalogos(db: Session | None = Depends(get_optional_db)):
    if use_local_geojson():
        return local_list_catalogos()
    return list_catalogos(db)


@router.get("/leyenda")
def leyenda(db: Session | None = Depends(get_optional_db)):
    if use_local_geojson():
        return local_list_leyenda()
    return list_leyenda(db)

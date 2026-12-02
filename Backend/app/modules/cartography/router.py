from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.infrastructure.schemas import Filters, GeoJSONFeatureCollection
from .repository import get_map_geojson, list_puntos_interes, list_vias

router = APIRouter(tags=["Cartografía"])


@router.get("/puntos-interes", response_model=GeoJSONFeatureCollection)
def puntos_interes(filters: Annotated[Filters, Query()], db: Session = Depends(get_db)):
    return list_puntos_interes(db, filters)


@router.get("/vias", response_model=GeoJSONFeatureCollection)
def vias(filters: Annotated[Filters, Query()], db: Session = Depends(get_db)):
    return list_vias(db, filters)


@router.get("/mapa/geojson")
def mapa_geojson(filters: Annotated[Filters, Query()], db: Session = Depends(get_db)):
    return get_map_geojson(db, filters)

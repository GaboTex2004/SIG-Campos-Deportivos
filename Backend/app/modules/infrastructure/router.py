from typing import Annotated
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session
from app.core.config import use_local_geojson
from app.core.database import get_optional_db
from app.modules.cartography.local_geojson import (
    local_get_area_by_code,
    local_list_layer,
)
from .repository import get_area_by_code, list_areas, list_edificios
from .schemas import Filters, GeoJSONFeature, GeoJSONFeatureCollection

router = APIRouter(tags=["Infraestructura"])


@router.get("/areas", response_model=GeoJSONFeatureCollection)
def areas(filters: Annotated[Filters, Query()], db: Session | None = Depends(get_optional_db)):
    if use_local_geojson():
        return local_list_layer("area", filters)
    return list_areas(db, filters)


@router.get("/areas/{codigo}", response_model=GeoJSONFeature)
def area(
    codigo: Annotated[str, Path(pattern=r"^[A-Z0-9-]+$", max_length=80)],
    db: Session | None = Depends(get_optional_db),
):
    if use_local_geojson():
        return local_get_area_by_code(codigo)
    return get_area_by_code(db, codigo)


@router.get("/edificios", response_model=GeoJSONFeatureCollection)
def edificios(filters: Annotated[Filters, Query()], db: Session | None = Depends(get_optional_db)):
    if use_local_geojson():
        return local_list_layer("edificio", filters)
    return list_edificios(db, filters)

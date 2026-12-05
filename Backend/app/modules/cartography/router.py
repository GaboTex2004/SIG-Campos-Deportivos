from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.config import use_local_geojson
from app.core.database import get_optional_db
from app.modules.infrastructure.schemas import Filters, GeoJSONFeatureCollection
from .arcgis_package import build_arcgis_package_response, get_arcgis_package_info
from .local_geojson import local_get_map_geojson, local_list_layer
from .repository import get_map_geojson, list_puntos_interes, list_vias

router = APIRouter(tags=["Cartografía"])


@router.get("/puntos-interes", response_model=GeoJSONFeatureCollection)
def puntos_interes(
    filters: Annotated[Filters, Query()],
    db: Session | None = Depends(get_optional_db),
):
    if use_local_geojson():
        return local_list_layer("punto_interes", filters)
    return list_puntos_interes(db, filters)


@router.get("/vias", response_model=GeoJSONFeatureCollection)
def vias(
    filters: Annotated[Filters, Query()],
    db: Session | None = Depends(get_optional_db),
):
    if use_local_geojson():
        return local_list_layer("via", filters)
    return list_vias(db, filters)


@router.get("/mapa/geojson")
def mapa_geojson(
    filters: Annotated[Filters, Query()],
    db: Session | None = Depends(get_optional_db),
):
    if use_local_geojson():
        return local_get_map_geojson(filters)
    return get_map_geojson(db, filters)


@router.get("/cartografia/paquete-arcgis/info")
def arcgis_package_info():
    """Metadatos del paquete ArcGIS (.zip) generado por Python/GeoPandas (definitivo o preliminar)."""
    return get_arcgis_package_info()


@router.get("/cartografia/paquete-arcgis.zip")
def arcgis_package_download(
    variant: Literal["conciliado", "osm"] = Query(default="conciliado"),
):
    """Descarga directa del paquete ArcGIS (.zip) generado por el pipeline GIS Python."""
    return build_arcgis_package_response(variant)

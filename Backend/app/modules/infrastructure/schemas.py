import math
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class Filters(BaseModel):
    q: str = Field(default="", max_length=120)
    sede: str = Field(default="", max_length=60, pattern=r"^[A-Z0-9-]*$")
    tipo: str = Field(default="", max_length=60, pattern=r"^[A-Z0-9_-]*$")
    bbox: str | None = None

    @field_validator("bbox")
    @classmethod
    def valid_bbox(cls, value: str | None):
        if value is None or value == "":
            return None
        try:
            a, b, c, d = map(float, value.split(","))
            if not all(map(math.isfinite, [a, b, c, d])) or not (
                -180 <= a < c <= 180 and -90 <= b < d <= 90
            ):
                raise ValueError()
        except ValueError:
            raise ValueError("bbox debe contener oeste,sur,este,norte válidos")
        return value


def parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    west, south, east, north = map(float, bbox.split(","))
    return west, south, east, north


class GeoJSONFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: str
    geometry: dict[str, Any]
    properties: dict[str, Any]


class GeoJSONFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    crs: str = "EPSG:4326"
    layer: str
    features: list[GeoJSONFeature]

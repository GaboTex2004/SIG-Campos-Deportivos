from pydantic import BaseModel, Field, field_validator
import math

class Filters(BaseModel):
    q: str = Field(default="", max_length=120)
    sede: str = Field(default="", max_length=60, pattern=r"^[A-Z0-9-]*$")
    tipo: str = Field(default="", max_length=60, pattern=r"^[A-Z0-9_-]*$")
    bbox: str | None = None
    @field_validator("bbox")
    @classmethod
    def valid_bbox(cls, value):
        if value is None:
            return value
        try:
            a,b,c,d = map(float, value.split(","))
            if not all(map(math.isfinite, [a,b,c,d])) or not (-180 <= a < c <= 180 and -90 <= b < d <= 90):
                raise ValueError()
        except ValueError:
            raise ValueError("bbox debe contener oeste,sur,este,norte válidos")
        return value

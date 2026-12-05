from typing import Literal
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from app.core.errors import unavailable


class Settings(BaseSettings):
    database_url: SecretStr = SecretStr("")
    data_source: Literal["postgis", "geojson"] = "postgis"
    gis_data_dir: str = "/gis-data"
    gis_cartography_dir: str = "/gis-cartography"
    app_env: str = "development"
    log_level: str = "info"
    model_config = SettingsConfigDict(extra="ignore")


settings = Settings()


def is_production() -> bool:
    return settings.app_env.strip().lower() in {"production", "prod"}


def use_local_geojson() -> bool:
    if settings.data_source == "geojson":
        if is_production():
            unavailable(
                "LOCAL_MODE_FORBIDDEN_IN_PROD",
                "El modo de trabajo local GeoJSON no está permitido en producción.",
            )
        return True
    return False

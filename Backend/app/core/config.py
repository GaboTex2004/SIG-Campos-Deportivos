from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: SecretStr = SecretStr("")
    app_env: str = "development"
    log_level: str = "info"
    model_config = SettingsConfigDict(extra="ignore")

settings = Settings()

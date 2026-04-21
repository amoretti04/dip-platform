from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "local"
    database_url: str = "sqlite+pysqlite:///./dip.db"
    redis_url: str = "redis://localhost:6379/0"
    raw_artifact_root: str = "./data/raw"
    source_card_root: str = "./source_cards"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache
def get_settings() -> Settings:
    return Settings()

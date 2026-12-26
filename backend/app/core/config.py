from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_name: str = "Manage 2.0"
    database_url: str
    secret_key: str
    access_token_expire_minutes: int = 480
    cookie_name: str = "manage2_session"
    cookie_secure: bool = True
    cors_origins: list[str] = []
    # FR-AUTH-03: when true only administrators (and super-administrators) can delete records.
    # Default used until the choice is saved in the settings page (FR-96c).
    only_admin_can_delete: bool = True
    # Files kept outside the web root and served only through the API (SPEC sez. 9): the logo of
    # the proposal PDF is `<storage_dir>/layout/logo/<LOGO setting>` (FR-94).
    storage_dir: Path = Path("storage")


@lru_cache
def get_settings() -> Settings:
    return Settings()

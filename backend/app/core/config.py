from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import SecretStr, field_validator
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
    # Reminder emails (FR-63), sent by app.jobs.reminders. Nothing is sent unless enabled, and
    # nothing that was due before `reminders_start_at` (local time).
    reminders_enabled: bool = False
    reminders_start_at: datetime | None = None
    smtp_host: str = ""
    smtp_port: int = 25
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_ssl: bool = False
    reminder_from_email: str = ""
    reminder_from_name: str = "Manage 2.0"
    # Daily activity report (FR-100), sent by app.jobs.daily_report with the mail settings above.
    daily_report_enabled: bool = False

    # Calendar invitations of the reminders (FR-62), sent on save with the mail settings above.
    invites_enabled: bool = False

    @field_validator("reminders_start_at", mode="before")
    @classmethod
    def _empty_is_none(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("reminders_start_at")
    @classmethod
    def _local_naive(cls, value: datetime | None) -> datetime | None:
        if value is None or value.tzinfo is None:
            return value
        return value.astimezone(ZoneInfo("Europe/Rome")).replace(tzinfo=None)


@lru_cache
def get_settings() -> Settings:
    return Settings()

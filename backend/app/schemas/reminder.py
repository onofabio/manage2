from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.clock import LOCAL_TZ

# `reminders.text` is a TEXT column of a latin1 table: 65535 bytes, one byte per character.
REMINDER_TEXT_MAX = 65535
# `reminders.users` is TINYTEXT: at most 255 bytes of comma-separated usernames.
REMINDER_USERS_MAX = 255
# `alert` = minutes of notice before the due date; -1 = no notice (legacy convention).
NO_ALERT = -1


class ReminderTypeOption(BaseModel):
    """Row of `reminderTypes`; `text` is the legacy English label, translated by the UI."""

    id: int
    text: str


class ReminderOptions(BaseModel):
    """Values for the reminder form: types and the users a reminder can be assigned to."""

    types: list[ReminderTypeOption]
    users: list[str]


class CompanyReminderItem(BaseModel):
    """Row of the "Promemoria" tab of the company page (FR-14, FR-60).

    `text` is shown without the legacy " - Azienda: ..." suffix (FR-61), which stays in the
    database.
    """

    id: int
    reminder_type: int
    reminder_type_text: str
    text: str
    due_datetime: datetime | None
    alert: int
    users: list[str]
    creator_user: str
    closed: bool
    insert_datetime: datetime | None
    last_update_datetime: datetime | None


class CompanyReminderWrite(BaseModel):
    """Editable fields of a reminder (FR-60)."""

    reminder_type: int = Field(ge=1)
    text: str = Field(max_length=REMINDER_TEXT_MAX)
    due_datetime: datetime
    alert: int = Field(ge=NO_ALERT, le=2_147_483_647)
    users: list[str] = Field(min_length=1)

    @field_validator("text")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("required")
        return value

    @field_validator("users")
    @classmethod
    def _clean_users(cls, value: list[str]) -> list[str]:
        users = list(dict.fromkeys(u.strip() for u in value if u.strip()))
        if not users:
            raise ValueError("required")
        return users

    @field_validator("due_datetime")
    @classmethod
    def _naive_local(cls, value: datetime) -> datetime:
        """The legacy columns hold naive Europe/Rome time, to the minute."""
        if value.tzinfo is not None:
            value = value.astimezone(LOCAL_TZ).replace(tzinfo=None)
        return value.replace(second=0, microsecond=0)


class ReminderStateWrite(BaseModel):
    """FR-64: close or reopen a reminder."""

    closed: bool

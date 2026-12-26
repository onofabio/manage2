from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.clock import LOCAL_TZ

# `notes.text` is a TEXT column of a latin1 table: 65535 bytes, one byte per character.
NOTE_TEXT_MAX = 65535


class NoteTypeOption(BaseModel):
    """Row of `noteTypes`; `text` is the legacy English label, translated by the UI."""

    id: int
    text: str


class CompanyNoteItem(BaseModel):
    """Row of the "Note" tab of the company page (FR-14, FR-70)."""

    id: int
    note_type: int
    note_type_text: str
    text: str
    user: str
    note_datetime: datetime | None
    insert_datetime: datetime | None
    last_update_datetime: datetime | None


class CompanyNoteWrite(BaseModel):
    """Editable fields of a note. Without a date the note is dated now (legacy rule)."""

    note_type: int = Field(ge=1)
    text: str = Field(max_length=NOTE_TEXT_MAX)
    note_datetime: datetime | None = None

    @field_validator("text")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("required")
        return value

    @field_validator("note_datetime")
    @classmethod
    def _naive_local(cls, value: datetime | None) -> datetime | None:
        """The legacy columns hold naive Europe/Rome time, to the minute."""
        if value is None:
            return None
        if value.tzinfo is not None:
            value = value.astimezone(LOCAL_TZ).replace(tzinfo=None)
        return value.replace(second=0, microsecond=0)

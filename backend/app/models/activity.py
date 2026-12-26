"""Notes, reminders and attachments: polymorphic on (entityType, idEntity), no FK."""

from datetime import datetime

from sqlalchemy import Index, Integer, String, Text
from sqlalchemy.dialects.mysql import TINYINT, TINYTEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.csv_list import join_csv, split_csv
from app.models.types import LegacyDateTime


class NoteType(Base):
    __tablename__ = "noteTypes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(String(50))


class Note(Base):
    __tablename__ = "notes"
    __table_args__ = (Index("idEntity", "idEntity"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user: Mapped[str] = mapped_column(String(50))  # username
    id_entity: Mapped[int] = mapped_column("idEntity", Integer)
    entity_type: Mapped[str] = mapped_column("entityType", String(10))
    text: Mapped[str] = mapped_column(Text)
    note_datetime: Mapped[datetime | None] = mapped_column("noteDateTime", LegacyDateTime)
    insert_datetime: Mapped[datetime] = mapped_column("insertDateTime", LegacyDateTime)
    last_update_datetime: Mapped[datetime] = mapped_column("lastUpdateDateTime", LegacyDateTime)
    note_type: Mapped[int] = mapped_column("noteType", TINYINT)  # noteTypes.id


class ReminderType(Base):
    __tablename__ = "reminderTypes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str | None] = mapped_column(String(50))


class Reminder(Base):
    """`alert` = minutes of notice before dueDateTime; `state` 0 = open, 1 = closed."""

    __tablename__ = "reminders"
    __table_args__ = (Index("idEntity", "idEntity"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    creator_user: Mapped[str | None] = mapped_column("creatorUser", String(50))
    users: Mapped[str | None] = mapped_column(TINYTEXT)  # comma-separated usernames
    id_entity: Mapped[int] = mapped_column("idEntity", Integer)
    entity_type: Mapped[str] = mapped_column("entityType", String(10))
    text: Mapped[str] = mapped_column(Text)
    due_datetime: Mapped[datetime] = mapped_column("dueDateTime", LegacyDateTime)
    alert: Mapped[int] = mapped_column(Integer)
    state: Mapped[int] = mapped_column(TINYINT, server_default="0")
    email: Mapped[str | None] = mapped_column(String(100))
    reminder_type: Mapped[int] = mapped_column("reminderType", TINYINT)  # reminderTypes.id
    insert_datetime: Mapped[datetime | None] = mapped_column("insertDateTime", LegacyDateTime)
    last_update_datetime: Mapped[datetime | None] = mapped_column(
        "lastUpdateDateTime", LegacyDateTime
    )
    # Added by migration 0002: when the notification email was last sent (FR-63).
    notified_at: Mapped[datetime | None] = mapped_column("notifiedAt", LegacyDateTime)

    @property
    def assigned_users(self) -> list[str]:
        return split_csv(self.users)

    @assigned_users.setter
    def assigned_users(self, usernames: list[str]) -> None:
        self.users = join_csv(usernames)


class Attachment(Base):
    __tablename__ = "attachments"
    __table_args__ = (Index("idEntity", "idEntity"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user: Mapped[str] = mapped_column(String(50))
    id_entity: Mapped[int] = mapped_column("idEntity", Integer)
    entity_type: Mapped[str] = mapped_column("entityType", String(10))
    file_name: Mapped[str | None] = mapped_column("fileName", String(100))
    path: Mapped[str] = mapped_column(String(100))
    insert_datetime: Mapped[datetime] = mapped_column("insertDateTime", LegacyDateTime)
    last_update_datetime: Mapped[datetime] = mapped_column("lastUpdateDateTime", LegacyDateTime)

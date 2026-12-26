from datetime import datetime

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import LegacyDateTime


class History(Base):
    """Table `history`: audit log (FR-DATA-05). Messages keep the legacy wording."""

    __tablename__ = "history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    history_datetime: Mapped[datetime] = mapped_column("historyDateTime", LegacyDateTime)
    id_entity: Mapped[int] = mapped_column("idEntity", Integer)
    entity_type: Mapped[str] = mapped_column("entityType", String(20))
    user: Mapped[str | None] = mapped_column(String(50), server_default="manage")
    message: Mapped[str] = mapped_column(Text)

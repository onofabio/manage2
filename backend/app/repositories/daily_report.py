"""Queries of the daily report job (FR-100). Read only."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.history import History


def events(db: Session, start: datetime, end: datetime) -> Sequence[History]:
    """History from `start` to `end` included, oldest first."""
    query = (
        select(History)
        .where(History.history_datetime >= start, History.history_datetime <= end)
        .order_by(History.history_datetime, History.id)
    )
    return db.scalars(query).all()

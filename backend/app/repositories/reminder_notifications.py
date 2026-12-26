"""Queries of the reminder email job (FR-63)."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import CursorResult, or_, select, update
from sqlalchemy.orm import Session

from app.models.activity import Reminder, ReminderType
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.proposal import Proposal
from app.models.user import User


def candidates(db: Session, due_since: datetime) -> list[tuple[Reminder, str | None]]:
    """Open reminders with a notice, not due earlier than `due_since`, with their type."""
    query = (
        select(Reminder, ReminderType.text)
        .outerjoin(ReminderType, ReminderType.id == Reminder.reminder_type)
        .where(Reminder.state == 0, Reminder.alert >= 0, Reminder.due_datetime >= due_since)
        .order_by(Reminder.due_datetime, Reminder.id)
    )
    return [(reminder, type_text) for reminder, type_text in db.execute(query)]


def users_by_name(db: Session, usernames: Sequence[str]) -> dict[str, User]:
    """Users by lower-case username (the column is case insensitive)."""
    users = db.scalars(select(User).where(User.username.in_(usernames)))
    return {user.username.lower(): user for user in users}


def customer(db: Session, customer_id: int) -> Customer | None:
    return db.get(Customer, customer_id)


def contact(db: Session, contact_id: int) -> Contact | None:
    return db.get(Contact, contact_id)


def proposal(db: Session, proposal_id: int) -> Proposal | None:
    return db.get(Proposal, proposal_id)


def claim(
    db: Session, reminder_id: int, *, due: datetime, alert: int, moment: datetime, now: datetime
) -> bool:
    """Mark the reminder as notified, only if it is still as it was read and not already
    notified: of two overlapping runs one gets True. lastUpdateDateTime is left alone."""
    statement = (
        update(Reminder)
        .where(
            Reminder.id == reminder_id,
            Reminder.state == 0,
            Reminder.due_datetime == due,
            Reminder.alert == alert,
            or_(Reminder.notified_at.is_(None), Reminder.notified_at < moment),
        )
        .values(notified_at=now)
        .execution_options(synchronize_session=False)
    )
    result = db.execute(statement)
    assert isinstance(result, CursorResult)
    return result.rowcount == 1


def restore(db: Session, reminder_id: int, *, claimed: datetime, previous: datetime | None) -> None:
    """Undo a claim when nothing was sent."""
    db.execute(
        update(Reminder)
        .where(Reminder.id == reminder_id, Reminder.notified_at == claimed)
        .values(notified_at=previous)
        .execution_options(synchronize_session=False)
    )

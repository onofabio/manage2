from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.activity import Reminder, ReminderType


def reminder_types(db: Session) -> list[ReminderType]:
    return list(db.scalars(select(ReminderType).order_by(ReminderType.id)).all())


def get_reminder_type(db: Session, type_id: int) -> ReminderType | None:
    return db.get(ReminderType, type_id)


def list_for_entity(db: Session, entity_type: str, entity_id: int) -> list[tuple[Reminder, str]]:
    """Reminders of an entity with their type label (the service sorts them)."""
    query = (
        select(Reminder, ReminderType.text)
        .outerjoin(ReminderType, ReminderType.id == Reminder.reminder_type)
        .where(Reminder.entity_type == entity_type, Reminder.id_entity == entity_id)
    )
    return [(reminder, text or "") for reminder, text in db.execute(query).all()]


def get_for_entity(
    db: Session, entity_type: str, entity_id: int, reminder_id: int
) -> Reminder | None:
    reminder = db.get(Reminder, reminder_id)
    if reminder is None or reminder.entity_type != entity_type or reminder.id_entity != entity_id:
        return None
    return reminder

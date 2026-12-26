from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.activity import Attachment, Note, Reminder
from app.models.base import ENTITY_CUSTOMER
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.history import History
from app.models.proposal import Proposal


def get(db: Session, company_id: int) -> Customer | None:
    return db.get(Customer, company_id)


def find_duplicate(db: Session, field: str, value: str, exclude_id: int | None) -> int | None:
    """FR-DATA-01: id of another company with the same value (database collation decides
    case sensitivity, as in the legacy app)."""
    column = getattr(Customer, field)
    query = select(Customer.id).where(column == value)
    if exclude_id is not None:
        query = query.where(Customer.id != exclude_id)
    return db.scalar(query.limit(1))


def counts(db: Session, company_id: int) -> dict[str, int]:
    def entity_count(model: type[Note] | type[Reminder] | type[Attachment]) -> int:
        condition = and_(model.id_entity == company_id, model.entity_type == ENTITY_CUSTOMER)
        if model is Reminder:
            condition = and_(condition, Reminder.state == 0)  # open only (FR-71, legacy)
        return db.scalar(select(func.count()).select_from(model).where(condition)) or 0

    contacts = select(func.count()).select_from(Contact).where(Contact.id_customer == company_id)
    proposals = select(func.count()).select_from(Proposal).where(Proposal.id_customer == company_id)
    return {
        "contacts": db.scalar(contacts) or 0,
        "proposals": db.scalar(proposals) or 0,
        "notes": entity_count(Note),
        "reminders": entity_count(Reminder),
        "attachments": entity_count(Attachment),
    }


def get_key_contact(db: Session, company_id: int) -> Contact | None:
    query = select(Contact).where(Contact.id_customer == company_id, Contact.key_contact == 1)
    return db.scalar(query.order_by(Contact.id).limit(1))


def add_history(db: Session, history: History) -> None:
    db.add(history)

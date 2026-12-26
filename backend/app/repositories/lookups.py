"""Tables of the choices offered by the forms (FR-98)."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.models.activity import Note, NoteType, Reminder, ReminderType
from app.models.customer import Customer
from app.models.lookup import CustomerLegalStatus, Referrer
from app.models.proposal import ProposalItem, ProposalProduct
from app.schemas.settings import LookupTable

LookupRow = CustomerLegalStatus | Referrer | NoteType | ReminderType | ProposalProduct


@dataclass(frozen=True)
class Lookup:
    model: type[Any]
    name: InstrumentedAttribute[Any]
    max_length: int
    label: str  # in the history
    used_by: InstrumentedAttribute[Any]
    # The records keep the text of the value, not its id.
    by_name: bool = False


LOOKUPS: dict[LookupTable, Lookup] = {
    LookupTable.legal_statuses: Lookup(
        CustomerLegalStatus,
        CustomerLegalStatus.name,
        30,
        "legal status",
        Customer.legal_status,
        by_name=True,
    ),
    LookupTable.referrers: Lookup(Referrer, Referrer.value, 100, "referrer", Customer.referrer),
    LookupTable.note_types: Lookup(NoteType, NoteType.text, 50, "note type", Note.note_type),
    LookupTable.reminder_types: Lookup(
        ReminderType, ReminderType.text, 50, "reminder type", Reminder.reminder_type
    ),
    # 20 is the size of proposalItems.code, where the code is copied.
    LookupTable.products: Lookup(
        ProposalProduct, ProposalProduct.code, 20, "product", ProposalItem.code, by_name=True
    ),
}


def rows(db: Session, lookup: Lookup) -> list[tuple[LookupRow, int]]:
    """Every value with the number of records that use it, in the order of the forms."""
    key = lookup.name if lookup.by_name else lookup.model.id
    usage = (
        select(func.count()).where(lookup.used_by == key).correlate(lookup.model).scalar_subquery()
    )
    by_id = lookup.model in (NoteType, ReminderType)
    order = lookup.model.id if by_id else lookup.name
    query = select(lookup.model, usage).order_by(order, lookup.model.id)
    return [(row, count) for row, count in db.execute(query).all()]


def get(db: Session, lookup: Lookup, item_id: int) -> LookupRow | None:
    row: LookupRow | None = db.get(lookup.model, item_id)
    return row


def usage(db: Session, lookup: Lookup, row: LookupRow) -> int:
    key = getattr(row, lookup.name.key) if lookup.by_name else row.id
    return db.scalar(select(func.count()).where(lookup.used_by == key)) or 0


def name_exists(db: Session, lookup: Lookup, name: str, exclude_id: int | None) -> bool:
    """Compared by the database, so without distinction between upper and lower case."""
    query = select(lookup.model.id).where(lookup.name == name)
    if exclude_id is not None:
        query = query.where(lookup.model.id != exclude_id)
    return db.scalar(query.limit(1)) is not None


def rename_legal_status(db: Session, old: str, new: str) -> None:
    """Companies keep the text of the legal status: they follow the new name."""
    db.execute(
        update(Customer)
        .where(Customer.legal_status == old)
        .values(legal_status=new)
        .execution_options(synchronize_session=False)
    )

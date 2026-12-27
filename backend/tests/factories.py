"""Builders for legacy rows: NOT NULL columns without a default are filled with ""."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.activity import Note, Reminder
from app.models.base import ENTITY_CUSTOMER
from app.models.customer import Customer
from app.models.proposal import Proposal
from app.models.user import User

PASSWORD = "correct-horse-battery"

_CUSTOMER_REQUIRED = (
    "zip", "city", "country", "state", "telephone", "email",
    "address_operational", "zip_operational", "city_operational", "country_operational",
    "state_operational", "telephone_operational", "fax_operational", "email_operational",
    "pec_operational", "vat", "cf", "url", "contact", "contact_email",
)  # fmt: skip


def make_user(db: Session, username: str, *, perms: int = 0, admin: bool = False) -> User:
    user = User(
        username=username,
        email=f"{username}@example.com",
        password=hash_password(PASSWORD),
        administrator=1 if admin else 0,
        superadmin=0,
        perms=perms,
    )
    db.add(user)
    db.flush()
    return user


def make_customer(db: Session, company: str, **values: Any) -> Customer:
    data: dict[str, Any] = dict.fromkeys(_CUSTOMER_REQUIRED, "")
    data.update(insert_datetime=datetime(2026, 1, 1, 9, 0), active=1, status="", type="other")
    data.update(values)
    customer = Customer(company=company, **data)
    db.add(customer)
    db.flush()
    return customer


def make_proposal(db: Session, customer: Customer) -> Proposal:
    proposal = Proposal(id_customer=customer.id, status="open")
    db.add(proposal)
    db.flush()
    return proposal


def make_note(db: Session, customer: Customer) -> Note:
    now = datetime(2026, 1, 1, 9, 0)
    note = Note(
        user="admin",
        id_entity=customer.id,
        entity_type=ENTITY_CUSTOMER,
        text="nota",
        note_datetime=now,
        insert_datetime=now,
        last_update_datetime=now,
        note_type=1,
    )
    db.add(note)
    db.flush()
    return note


def make_reminder(db: Session, customer: Customer) -> Reminder:
    reminder = Reminder(
        creator_user="admin",
        users="admin",
        id_entity=customer.id,
        entity_type=ENTITY_CUSTOMER,
        text="richiamare",
        due_datetime=datetime(2026, 2, 1, 9, 0),
        alert=0,
        reminder_type=1,
    )
    db.add(reminder)
    db.flush()
    return reminder


def make_due_reminder(
    db: Session,
    entity_id: int,
    due: datetime,
    *,
    users: str = "anna,luca",
    alert: int = 30,
    state: int = 0,
    entity_type: str = ENTITY_CUSTOMER,
    text: str = "richiamare",
    last_update: datetime | None = None,
    notified_at: datetime | None = None,
    reminder_type: int = 1,
) -> Reminder:
    """A reminder as the job reads it (FR-63). `last_update` defaults to two days before due."""
    saved = last_update or due - timedelta(days=2)
    reminder = Reminder(
        creator_user="admin",
        users=users,
        id_entity=entity_id,
        entity_type=entity_type,
        text=text,
        due_datetime=due,
        alert=alert,
        state=state,
        reminder_type=reminder_type,
        insert_datetime=saved,
        last_update_datetime=saved,
        notified_at=notified_at,
    )
    db.add(reminder)
    db.flush()
    return reminder

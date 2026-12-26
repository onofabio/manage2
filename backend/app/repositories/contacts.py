from typing import Any

from sqlalchemy import ColumnElement, and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.core.visibility import assigned_to
from app.models.activity import Reminder
from app.models.base import ENTITY_CONTACT
from app.models.contact import Contact
from app.models.customer import Customer
from app.repositories.companies import like_term
from app.schemas.contact import ContactListParams, ContactSortField

# Open reminders of a contact (FR-71, legacy rule).
REMINDER_COUNT = (
    select(func.count())
    .select_from(Reminder)
    .where(
        and_(
            Reminder.id_entity == Contact.id,
            Reminder.entity_type == ENTITY_CONTACT,
            Reminder.state == 0,
        )
    )
    .correlate(Contact)
    .scalar_subquery()
)


def list_for_company(db: Session, company_id: int) -> list[tuple[Contact, int]]:
    """Contacts of a company: key contact first, then by last and first name."""
    query = (
        select(Contact, REMINDER_COUNT)
        .where(Contact.id_customer == company_id)
        .order_by(
            func.coalesce(Contact.key_contact, 0).desc(),
            Contact.last_name,
            Contact.first_name,
            Contact.id,
        )
    )
    return [(contact, int(count)) for contact, count in db.execute(query).all()]


def get_for_company(db: Session, company_id: int, contact_id: int) -> Contact | None:
    contact = db.get(Contact, contact_id)
    return contact if contact is not None and contact.id_customer == company_id else None


def reminder_count(db: Session, contact_id: int) -> int:
    condition = and_(
        Reminder.id_entity == contact_id,
        Reminder.entity_type == ENTITY_CONTACT,
        Reminder.state == 0,
    )
    return db.scalar(select(func.count()).select_from(Reminder).where(condition)) or 0


def _text(column: Any) -> ColumnElement[str]:
    return func.trim(func.coalesce(column, ""))


# The list shows the phone, or the office phone when it is missing.
_PHONE = case((_text(Contact.phone) != "", _text(Contact.phone)), else_=_text(Contact.office_phone))

_SORT_COLUMNS: dict[ContactSortField, ColumnElement[str]] = {
    ContactSortField.name: func.trim(
        func.concat(_text(Contact.last_name), " ", _text(Contact.first_name))
    ),
    ContactSortField.company: _text(Customer.company),
    ContactSortField.role: _text(Contact.role),
    ContactSortField.email: _text(Contact.email),
    ContactSortField.phone: _PHONE,
    ContactSortField.mobile: _text(Contact.mobile),
}


def _order(params: ContactListParams) -> list[ColumnElement[Any]]:
    descending = params.direction == "desc"
    if params.sort is ContactSortField.reminder_count:
        order: list[ColumnElement[Any]] = [
            REMINDER_COUNT.desc() if descending else REMINDER_COUNT.asc()
        ]
    else:
        column = _SORT_COLUMNS[params.sort]
        # Rows without a value always come last, or they would fill the first pages.
        order = [case((column == "", 1), else_=0), column.desc() if descending else column.asc()]
    return [*order, _text(Contact.last_name), _text(Contact.first_name), Contact.id.asc()]


def _conditions(params: ContactListParams) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if params.search and params.search.strip():
        term = like_term(" ".join(params.search.split()))
        first, last = _text(Contact.first_name), _text(Contact.last_name)
        conditions.append(
            or_(
                func.concat(first, " ", last).ilike(term),
                func.concat(last, " ", first).ilike(term),
                *(
                    column.ilike(term)
                    for column in (
                        Customer.company,
                        Contact.role,
                        Contact.email,
                        Contact.email2,
                        Contact.phone,
                        Contact.mobile,
                        Contact.office_phone,
                        Contact.office_phone2,
                    )
                ),
            )
        )
    if params.assigned_user:
        conditions.append(assigned_to(params.assigned_user))
    if params.has_company is not None:
        conditions.append(Customer.id.is_not(None) if params.has_company else Customer.id.is_(None))
    for column, value in (
        (Contact.key_contact, params.key_contact),
        (Contact.opt_out, params.opt_out),
    ):
        if value is not None:
            flag = func.coalesce(column, 0)
            conditions.append(flag != 0 if value else flag == 0)
    return conditions


def list_contacts(
    db: Session, params: ContactListParams, visibility: ColumnElement[bool] | None
) -> tuple[list[tuple[Contact, Customer | None, int]], int]:
    """FR-30. A contact whose company no longer exists is listed as one without company."""
    conditions = _conditions(params)
    if visibility is not None:
        conditions.append(visibility)
    on = Customer.id == Contact.id_customer
    total = db.scalar(
        select(func.count()).select_from(Contact).outerjoin(Customer, on).where(*conditions)
    )
    query = (
        select(Contact, Customer, REMINDER_COUNT)
        .outerjoin(Customer, on)
        .where(*conditions)
        .order_by(*_order(params))
        .offset((params.page - 1) * params.page_size)
        .limit(params.page_size)
    )
    rows: list[tuple[Contact, Customer | None, int]] = [
        (contact, company, int(count)) for contact, company, count in db.execute(query).all()
    ]
    return rows, total or 0


def get_with_company(db: Session, contact_id: int) -> tuple[Contact, Customer | None] | None:
    contact = db.get(Contact, contact_id)
    if contact is None:
        return None
    return contact, db.get(Customer, contact.id_customer) if contact.id_customer else None

"""Company page, "Dati generali" tab: read, create and update (FR-14, FR-17, FR-18)."""

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.permissions import Permission
from app.core.visibility import can_delete_company_records, can_edit_company, can_view_company
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.history import History
from app.models.lookup import (
    CUSTOMER_PRIORITIES,
    CUSTOMER_STATUSES,
    CUSTOMER_TYPES,
    CustomerLegalStatus,
    Referrer,
)
from app.models.user import User
from app.repositories import attachments as attachments_repo
from app.repositories import company_detail as repo
from app.repositories import contacts as contacts_repo
from app.repositories import related as related_repo
from app.repositories import reminders as reminders_repo
from app.repositories import users as users_repo
from app.schemas.company_form import (
    CompanyCounts,
    CompanyDeletionSummary,
    CompanyFormOptions,
    CompanyRead,
    CompanyWrite,
    Option,
)
from app.schemas.contact import CompanyContactItem, CompanyContactWrite
from app.services import attachment_files
from app.services.assignees import check_assignees
from app.services.reminder_invites import Invites, snapshot

# Legacy history messages (crm-php classes/Customer.php), read by the daily report.
HISTORY_ADDED = "Added customer"
HISTORY_UPDATED = "Updated customer"
# Not written by the legacy app. With the name of the company: its row no longer exists, so the
# daily report could not tell which one it was.
HISTORY_DELETED = "Deleted customer: "
# The legacy app wrote no history for contacts; FR-DATA-05 asks for it.
HISTORY_CONTACT_ADDED = "Added contact"
HISTORY_CONTACT_UPDATED = "Updated contact"

# Length of customer.contactPhone, which mirrors the mobile of the key contact (FR-18).
KEY_CONTACT_MOBILE_MAX = 20

# Schema field -> Customer attribute, where the names differ.
_RENAMED = {
    "province": "country",
    "nation": "state",
    "province_operational": "country_operational",
    "nation_operational": "state_operational",
    "contact_last_name": "contact",
}
_SPECIAL = {"active", "assigned_users"}


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="company_not_found")


def load_visible(db: Session, user: User, company_id: int) -> Customer:
    company = repo.get(db, company_id)
    if company is None or not can_view_company(user, company):
        raise _not_found()  # FR-AUTH-01: an invisible company does not exist for the user
    return company


def _to_read(db: Session, user: User, company: Customer) -> CompanyRead:
    values: dict[str, Any] = {}
    for field in CompanyWrite.model_fields:
        if field in _SPECIAL:
            continue
        value = getattr(company, _RENAMED.get(field, field))
        values[field] = value if value is not None or field == "referrer" else ""
    return CompanyRead(
        **values,
        active=bool(company.active),
        assigned_users=company.assigned_users,
        id=company.id,
        insert_datetime=company.insert_datetime,
        last_update_datetime=company.last_update_datetime,
        counts=CompanyCounts(**repo.counts(db, company.id)),
        can_edit=can_edit_company(user, company),
        can_delete=can_delete_company_records(user, company),
    )


def _check_duplicates(db: Session, data: CompanyWrite, exclude_id: int | None) -> None:
    """FR-DATA-01 / AC-DATA-01: same name or same VAT number; empty values never clash."""
    for field in ("company", "vat"):
        value = getattr(data, field).strip()
        if value and repo.find_duplicate(db, field, value, exclude_id) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "company_exists", "field": field},
            )


def _apply(company: Customer, data: CompanyWrite) -> None:
    for field, value in data.model_dump(exclude=_SPECIAL).items():
        setattr(
            company, _RENAMED.get(field, field), value.strip() if isinstance(value, str) else value
        )
    company.active = 1 if data.active else 0
    company.assigned_users = data.assigned_users


def _sync_key_contact(db: Session, company: Customer) -> None:
    """FR-18: the key contact of the form is also a Contact with keyContact=1 (legacy rule:
    only when a first or last name is given)."""
    if not (company.contact or company.contact_first_name):
        return
    contact = repo.get_key_contact(db, company.id)
    if contact is None:
        contact = Contact(id_customer=company.id, key_contact=1)
        db.add(contact)
    contact.title = company.contact_title or ""
    contact.first_name = company.contact_first_name or ""
    contact.last_name = company.contact
    contact.role = company.contact_role or ""
    contact.email = company.contact_email
    contact.mobile = company.contact_phone or ""


def _history(db: Session, company: Customer, user: User, message: str) -> None:
    repo.add_history(
        db,
        History(
            history_datetime=now_local(),
            id_entity=company.id,
            entity_type=ENTITY_CUSTOMER,
            user=user.username,
            message=message,
        ),
    )


def get_company(db: Session, user: User, company_id: int) -> CompanyRead:
    return _to_read(db, user, load_visible(db, user, company_id))


def create_company(db: Session, user: User, data: CompanyWrite) -> CompanyRead:
    _check_duplicates(db, data, None)
    if not user.has_permission(Permission.READ_ALL) and user.username not in data.assigned_users:
        # Without READ_ALL the creator would lose sight of the new company (FR-AUTH-01).
        data = data.model_copy(update={"assigned_users": [*data.assigned_users, user.username]})
    check_assignees(db, data.assigned_users, [])
    now = now_local()
    company = Customer(insert_datetime=now, last_update_datetime=now, is_foreign=0)
    _apply(company, data)
    db.add(company)
    db.flush()
    _sync_key_contact(db, company)
    _history(db, company, user, HISTORY_ADDED)
    db.commit()
    return _to_read(db, user, company)


def update_company(db: Session, user: User, company_id: int, data: CompanyWrite) -> CompanyRead:
    company = load_visible(db, user, company_id)
    if not can_edit_company(user, company):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    _check_duplicates(db, data, company.id)
    check_assignees(db, data.assigned_users, company.assigned_users)
    _apply(company, data)
    company.last_update_datetime = now_local()
    _sync_key_contact(db, company)
    _history(db, company, user, HISTORY_UPDATED)
    db.commit()
    return _to_read(db, user, company)


def _load_deletable(db: Session, user: User, company_id: int) -> Customer:
    company = load_visible(db, user, company_id)
    if not can_delete_company_records(user, company):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    return company


def deletion_summary(db: Session, user: User, company_id: int) -> CompanyDeletionSummary:
    company = _load_deletable(db, user, company_id)
    return CompanyDeletionSummary(**related_repo.company_totals(db, company.id))


def delete_company(db: Session, user: User, company_id: int, invites: Invites) -> None:
    """FR-19 with FR-AUTH-03: physical delete of the company and of everything linked to it, in
    one transaction (FR-DATA-06)."""
    company = _load_deletable(db, user, company_id)
    _history(db, company, user, HISTORY_DELETED + (company.company or f"n. {company.id}"))
    # FR-62: the invitations of its reminders are cancelled; contacts and proposals have none.
    events = [
        snapshot(reminder, company=company.company, type_text=type_text or "")
        for reminder, type_text in reminders_repo.list_for_entity(db, ENTITY_CUSTOMER, company.id)
    ]
    paths = attachments_repo.paths_of_company(db, company.id)
    related_repo.delete_company(db, company)
    db.commit()
    attachment_files.remove_unused(db, paths)
    invites.deleted(db, events)


def form_options(db: Session) -> CompanyFormOptions:
    referrers = db.scalars(select(Referrer).order_by(Referrer.value)).all()
    legal = db.scalars(select(CustomerLegalStatus.name).order_by(CustomerLegalStatus.name)).all()
    return CompanyFormOptions(
        types=list(CUSTOMER_TYPES),
        statuses=list(CUSTOMER_STATUSES),
        priorities=list(CUSTOMER_PRIORITIES),
        legal_statuses=list(legal),
        referrers=[Option(id=r.id, value=r.value) for r in referrers],
        users=users_repo.usernames(db),
    )


def contact_item(contact: Contact, reminders: int) -> CompanyContactItem:
    return CompanyContactItem(
        id=contact.id,
        key_contact=bool(contact.key_contact),
        title=contact.title or "",
        first_name=contact.first_name or "",
        last_name=contact.last_name or "",
        role=contact.role or "",
        email=contact.email or "",
        email2=contact.email2 or "",
        phone=contact.phone or "",
        mobile=contact.mobile or "",
        office_phone=contact.office_phone or "",
        office_phone2=contact.office_phone2 or "",
        website=contact.website or "",
        note=contact.note or "",
        opt_out=bool(contact.opt_out),
        reminder_count=reminders,
    )


def list_contacts(db: Session, user: User, company_id: int) -> list[CompanyContactItem]:
    """FR-14 "Contatti" tab. A contact is visible when its company is (SPEC 4.2)."""
    load_visible(db, user, company_id)
    return [contact_item(c, n) for c, n in contacts_repo.list_for_company(db, company_id)]


def load_editable(db: Session, user: User, company_id: int) -> Customer:
    company = load_visible(db, user, company_id)
    if not can_edit_company(user, company):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    return company


def save_contact(
    db: Session, company: Customer | None, contact: Contact, data: CompanyContactWrite
) -> CompanyContactItem:
    """Shared with the contacts page (services/contacts.py), where `company` may be missing."""
    is_key = company is not None and bool(contact.key_contact)
    if is_key and len(data.mobile.strip()) > KEY_CONTACT_MOBILE_MAX:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "key_contact_mobile_too_long", "max_length": KEY_CONTACT_MOBILE_MAX},
        )
    for field in CompanyContactWrite.model_fields:
        if field != "opt_out":
            setattr(contact, field, getattr(data, field).strip())
    contact.opt_out = 1 if data.opt_out else 0
    db.flush()
    if company is not None and is_key:
        # FR-18 the other way round: the company keeps showing the same key contact.
        company.contact_title = contact.title
        company.contact_first_name = contact.first_name
        company.contact = contact.last_name or ""
        company.contact_role = contact.role
        company.contact_email = contact.email or ""
        company.contact_phone = contact.mobile
        company.last_update_datetime = now_local()
    return contact_item(contact, contacts_repo.reminder_count(db, contact.id))


def create_contact(
    db: Session, user: User, company_id: int, data: CompanyContactWrite
) -> CompanyContactItem:
    """FR-31 from the company page: a new contact linked to the company."""
    company = load_editable(db, user, company_id)
    contact = Contact(id_customer=company.id, key_contact=0)
    db.add(contact)
    item = save_contact(db, company, contact, data)
    contact_history(db, contact, user, HISTORY_CONTACT_ADDED)
    db.commit()
    return item


def update_contact(
    db: Session, user: User, company_id: int, contact_id: int, data: CompanyContactWrite
) -> CompanyContactItem:
    company = load_editable(db, user, company_id)
    contact = contacts_repo.get_for_company(db, company.id, contact_id)
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="contact_not_found")
    item = save_contact(db, company, contact, data)
    contact_history(db, contact, user, HISTORY_CONTACT_UPDATED)
    db.commit()
    return item


def contact_history(db: Session, contact: Contact, user: User, message: str) -> None:
    repo.add_history(
        db,
        History(
            history_datetime=now_local(),
            id_entity=contact.id,
            entity_type=ENTITY_CONTACT,
            user=user.username,
            message=message,
        ),
    )

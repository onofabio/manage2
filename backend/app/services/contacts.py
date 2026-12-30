"""Contacts page: list, create, update and delete, with or without a company (FR-30, FR-31)."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.permissions import Permission
from app.core.visibility import (
    assigned_to,
    can_delete_contact,
    can_edit_contact,
    can_view_contact,
    company_visibility,
)
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.history import History
from app.models.user import User
from app.repositories import companies as companies_repo
from app.repositories import company_detail as company_repo
from app.repositories import contacts as repo
from app.repositories import related as related_repo
from app.schemas.common import Page
from app.schemas.contact import (
    CompanyContactItem,
    ContactCompanyOption,
    ContactListItem,
    ContactListParams,
    ContactWrite,
)
from app.services.company_detail import (
    HISTORY_CONTACT_ADDED,
    HISTORY_CONTACT_UPDATED,
    contact_history,
    contact_item,
    load_editable,
    save_contact,
)
from app.services.vcard import VCard, contact_vcard

HISTORY_CONTACT_DELETED = "Deleted contact"

COMPANY_OPTIONS_LIMIT = 20


def _forbidden() -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")


def _unprocessable(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": code})


def _list_item(user: User, item: CompanyContactItem, company: Customer | None) -> ContactListItem:
    values = item.model_dump()
    # The flag means nothing when the company no longer exists.
    values["key_contact"] = item.key_contact and company is not None
    return ContactListItem(
        **values,
        company_id=company.id if company else None,
        company=company.company if company else "",
        can_edit=can_edit_contact(user, company),
        can_delete=can_delete_contact(user, company),
    )


def list_contacts(db: Session, user: User, params: ContactListParams) -> Page[ContactListItem]:
    """FR-30 with FR-AUTH-01: contacts follow their company; those without one need READ_ALL."""
    rows, total = repo.list_contacts(db, params, company_visibility(user))
    items = [
        _list_item(user, contact_item(c, reminders), company) for c, company, reminders in rows
    ]
    return Page(items=items, total=total, page=params.page, page_size=params.page_size)


def company_options(db: Session, user: User, search: str) -> list[ContactCompanyOption]:
    """Companies a contact can be linked to: those the user can edit (FR-AUTH-02)."""
    edits_all = user.has_permission(Permission.EDIT_ALL)
    condition = company_visibility(user) if edits_all else assigned_to(user.username)
    companies = companies_repo.search_by_name(db, search.strip(), condition, COMPANY_OPTIONS_LIMIT)
    return [ContactCompanyOption(id=c.id, company=c.company) for c in companies]


def _load(db: Session, user: User, contact_id: int) -> tuple[Contact, Customer | None]:
    found = repo.get_with_company(db, contact_id)
    if found is None or not can_view_contact(user, found[1]):
        # FR-AUTH-01: an invisible contact does not exist for the user
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="contact_not_found")
    return found


def export_vcard(db: Session, user: User, contact_id: int) -> VCard:
    """FR-32: whoever sees the contact can download it. Nothing is written."""
    contact, company = _load(db, user, contact_id)
    return contact_vcard(contact, company)


def _target_company(db: Session, user: User, company_id: int | None) -> Customer | None:
    """The company chosen in the form. Without READ_ALL and EDIT_ALL it is mandatory, or the
    user would lose sight of the contact."""
    if company_id is not None:
        return load_editable(db, user, company_id)
    if not (can_view_contact(user, None) and can_edit_contact(user, None)):
        raise _unprocessable("company_required")
    return None


def create_contact(db: Session, user: User, data: ContactWrite) -> ContactListItem:
    company = _target_company(db, user, data.company_id)
    contact = Contact(id_customer=company.id if company else 0, key_contact=0)
    db.add(contact)
    item = save_contact(db, company, contact, data)
    contact_history(db, contact, user, HISTORY_CONTACT_ADDED)
    db.commit()
    return _list_item(user, item, company)


def update_contact(db: Session, user: User, contact_id: int, data: ContactWrite) -> ContactListItem:
    contact, company = _load(db, user, contact_id)
    if not can_edit_contact(user, company):
        raise _forbidden()
    if data.company_id != (company.id if company else None):
        if company is not None and contact.key_contact:
            # The company form holds a copy of its key contact (FR-18).
            raise _unprocessable("key_contact_company_locked")
        company = _target_company(db, user, data.company_id)
        contact.id_customer = company.id if company else 0
        contact.key_contact = 0
    item = save_contact(db, company, contact, data)
    contact_history(db, contact, user, HISTORY_CONTACT_UPDATED)
    db.commit()
    return _list_item(user, item, company)


def _clear_key_contact(company: Customer) -> None:
    """FR-18: otherwise the next save of the company would create the contact again."""
    company.contact_title = ""
    company.contact_first_name = ""
    company.contact = ""
    company.contact_role = ""
    company.contact_email = ""
    company.contact_phone = ""
    company.last_update_datetime = now_local()


def delete_contact(db: Session, user: User, contact_id: int) -> None:
    """FR-31 with FR-AUTH-03: physical delete, with the notes and reminders of the contact."""
    contact, company = _load(db, user, contact_id)
    if not can_delete_contact(user, company):
        raise _forbidden()
    if company is None:
        contact_history(db, contact, user, HISTORY_CONTACT_DELETED)
    else:
        key_contact = company_repo.get_key_contact(db, company.id)
        if key_contact is not None and key_contact.id == contact.id:
            _clear_key_contact(company)
        # Like the notes: a deletion is logged on the parent, which the daily report can name.
        company_repo.add_history(
            db,
            History(
                history_datetime=now_local(),
                id_entity=company.id,
                entity_type=ENTITY_CUSTOMER,
                user=user.username,
                message=HISTORY_CONTACT_DELETED,
            ),
        )
    related_repo.delete_related(db, ENTITY_CONTACT, contact.id)
    db.delete(contact)
    db.commit()

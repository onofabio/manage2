from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import Page
from app.schemas.contact import (
    ContactCompanyOption,
    ContactListItem,
    ContactListParams,
    ContactWrite,
)
from app.services import contacts as contacts_service

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("")
def list_contacts(
    params: Annotated[ContactListParams, Query()], db: DbSession, user: CurrentUser
) -> Page[ContactListItem]:
    """FR-30 list with search and filters, FR-AUTH-01 visibility."""
    return contacts_service.list_contacts(db, user, params)


@router.get("/company-options")
def company_options(
    db: DbSession, user: CurrentUser, search: Annotated[str, Query(max_length=100)] = ""
) -> list[ContactCompanyOption]:
    """Companies the user can link a contact to, by name (at most 20)."""
    return contacts_service.company_options(db, user, search)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_contact(data: ContactWrite, db: DbSession, user: CurrentUser) -> ContactListItem:
    """FR-31; 422 `company_required` when the user cannot manage contacts without company."""
    return contacts_service.create_contact(db, user, data)


@router.get(
    "/{contact_id}/vcard",
    response_class=Response,
    responses={200: {"content": {"text/vcard": {}}}},
)
def contact_vcard(contact_id: int, db: DbSession, user: CurrentUser) -> Response:
    """FR-32: vCard of a contact the user can see (FR-AUTH-01)."""
    card = contacts_service.export_vcard(db, user, contact_id)
    return Response(
        content=card.content,
        media_type="text/vcard; charset=utf-8",
        headers={"Content-Disposition": card.content_disposition, "Cache-Control": "no-store"},
    )


@router.put("/{contact_id}")
def update_contact(
    contact_id: int, data: ContactWrite, db: DbSession, user: CurrentUser
) -> ContactListItem:
    """FR-31; 422 `key_contact_company_locked` when moving the key contact of a company."""
    return contacts_service.update_contact(db, user, contact_id, data)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, db: DbSession, user: CurrentUser) -> Response:
    """FR-31 with FR-AUTH-03 (only administrators when "only admin can delete" is on)."""
    contacts_service.delete_contact(db, user, contact_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

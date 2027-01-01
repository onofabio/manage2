from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import Auth, CurrentUser, DbSession, Invites, require_permission
from app.core.permissions import Permission
from app.schemas.attachment import AttachmentItem
from app.schemas.common import Page
from app.schemas.company import CompanyFilterOptions, CompanyListItem, CompanyListParams
from app.schemas.company_export import CompanyExportRequest
from app.schemas.company_form import (
    CompanyDeletionSummary,
    CompanyFormOptions,
    CompanyRead,
    CompanyWrite,
)
from app.schemas.contact import CompanyContactItem, CompanyContactWrite
from app.schemas.note import CompanyNoteItem, CompanyNoteWrite
from app.schemas.proposal import (
    CompanyProposalItem,
    CompanyProposalWrite,
    InvoiceNumber,
    ProposalStatusWrite,
)
from app.schemas.reminder import CompanyReminderItem, CompanyReminderWrite, ReminderStateWrite
from app.services import attachments as attachments_service
from app.services import companies as companies_service
from app.services import (
    company_detail,
    company_export,
    company_notes,
    company_proposals,
    company_reminders,
)
from app.services.proposal_pdf import PdfLanguage, proposal_pdf

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("")
def list_companies(
    params: Annotated[CompanyListParams, Query()], db: DbSession, user: CurrentUser
) -> Page[CompanyListItem]:
    """FR-10 list, FR-11 search, FR-12 filters, FR-AUTH-01 visibility."""
    return companies_service.list_companies(db, user, params)


@router.post(
    "/export",
    response_class=Response,
    dependencies=[Depends(require_permission(Permission.EXPORT_CSV))],
)
def export_companies(request: CompanyExportRequest, db: DbSession, auth: Auth) -> Response:
    """FR-21: the filtered companies as CSV or Excel, without pages."""
    file = company_export.export_companies(db, auth.user, auth.locale, request)
    return Response(
        content=file.content,
        media_type=file.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{file.filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/filters")
def filter_options(db: DbSession, user: CurrentUser) -> CompanyFilterOptions:
    return companies_service.filter_options(db, user)


@router.get("/form-options")
def form_options(db: DbSession, _user: CurrentUser) -> CompanyFormOptions:
    """Values for the selects of the company form (all users can be assigned)."""
    return company_detail.form_options(db)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_company(data: CompanyWrite, db: DbSession, user: CurrentUser) -> CompanyRead:
    """FR-14 create; 409 `company_exists` on duplicates (FR-DATA-01)."""
    return company_detail.create_company(db, user, data)


@router.get("/{company_id}")
def get_company(company_id: int, db: DbSession, user: CurrentUser) -> CompanyRead:
    """FR-14 company page; 404 when missing or not visible (FR-AUTH-01)."""
    return company_detail.get_company(db, user, company_id)


@router.put("/{company_id}")
def update_company(
    company_id: int, data: CompanyWrite, db: DbSession, user: CurrentUser
) -> CompanyRead:
    """FR-14 update; 403 without edit rights (FR-AUTH-02), 409 on duplicates (FR-DATA-01)."""
    return company_detail.update_company(db, user, company_id, data)


@router.get("/{company_id}/deletion-summary")
def get_deletion_summary(
    company_id: int, db: DbSession, user: CurrentUser
) -> CompanyDeletionSummary:
    """FR-19: what the deletion would remove, for the confirmation dialog."""
    return company_detail.deletion_summary(db, user, company_id)


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(company_id: int, db: DbSession, user: CurrentUser, invites: Invites) -> Response:
    """FR-19 with FR-AUTH-03 (only administrators when "only admin can delete" is on)."""
    company_detail.delete_company(db, user, company_id, invites)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{company_id}/contacts")
def list_company_contacts(
    company_id: int, db: DbSession, user: CurrentUser
) -> list[CompanyContactItem]:
    """FR-14 "Contatti" tab; 404 when the company is missing or not visible."""
    return company_detail.list_contacts(db, user, company_id)


@router.post("/{company_id}/contacts", status_code=status.HTTP_201_CREATED)
def create_company_contact(
    company_id: int, data: CompanyContactWrite, db: DbSession, user: CurrentUser
) -> CompanyContactItem:
    """FR-31 from the company page; needs edit rights on the company (FR-AUTH-02)."""
    return company_detail.create_contact(db, user, company_id, data)


@router.put("/{company_id}/contacts/{contact_id}")
def update_company_contact(
    company_id: int,
    contact_id: int,
    data: CompanyContactWrite,
    db: DbSession,
    user: CurrentUser,
) -> CompanyContactItem:
    """FR-31; editing the key contact also updates the key-contact fields of the company."""
    return company_detail.update_contact(db, user, company_id, contact_id, data)


@router.get("/{company_id}/notes")
def list_company_notes(company_id: int, db: DbSession, user: CurrentUser) -> list[CompanyNoteItem]:
    """FR-14 "Note" tab (FR-70), newest first; 404 when the company is not visible."""
    return company_notes.list_notes(db, user, company_id)


@router.post("/{company_id}/notes", status_code=status.HTTP_201_CREATED)
def create_company_note(
    company_id: int, data: CompanyNoteWrite, db: DbSession, user: CurrentUser
) -> CompanyNoteItem:
    """FR-70; needs edit rights on the company (FR-AUTH-02)."""
    return company_notes.create_note(db, user, company_id, data)


@router.put("/{company_id}/notes/{note_id}")
def update_company_note(
    company_id: int, note_id: int, data: CompanyNoteWrite, db: DbSession, user: CurrentUser
) -> CompanyNoteItem:
    """FR-70; 404 when the note belongs to another entity."""
    return company_notes.update_note(db, user, company_id, note_id, data)


@router.delete("/{company_id}/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_note(
    company_id: int, note_id: int, db: DbSession, user: CurrentUser
) -> Response:
    """FR-70 with FR-AUTH-03 (only administrators when "only admin can delete" is on)."""
    company_notes.delete_note(db, user, company_id, note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{company_id}/reminders")
def list_company_reminders(
    company_id: int, db: DbSession, user: CurrentUser
) -> list[CompanyReminderItem]:
    """FR-14 "Promemoria" tab (FR-60): open ones first, soonest due first."""
    return company_reminders.list_reminders(db, user, company_id)


@router.post("/{company_id}/reminders", status_code=status.HTTP_201_CREATED)
def create_company_reminder(
    company_id: int, data: CompanyReminderWrite, db: DbSession, user: CurrentUser, invites: Invites
) -> CompanyReminderItem:
    """FR-60; needs edit rights on the company (FR-AUTH-02)."""
    return company_reminders.create_reminder(db, user, company_id, data, invites)


@router.put("/{company_id}/reminders/{reminder_id}")
def update_company_reminder(
    company_id: int,
    reminder_id: int,
    data: CompanyReminderWrite,
    db: DbSession,
    user: CurrentUser,
    invites: Invites,
) -> CompanyReminderItem:
    """FR-60; 404 when the reminder belongs to another entity."""
    return company_reminders.update_reminder(db, user, company_id, reminder_id, data, invites)


@router.put("/{company_id}/reminders/{reminder_id}/state")
def set_company_reminder_state(
    company_id: int,
    reminder_id: int,
    data: ReminderStateWrite,
    db: DbSession,
    user: CurrentUser,
) -> CompanyReminderItem:
    """FR-64: close or reopen a reminder."""
    return company_reminders.set_state(db, user, company_id, reminder_id, data.closed)


@router.delete("/{company_id}/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_reminder(
    company_id: int, reminder_id: int, db: DbSession, user: CurrentUser, invites: Invites
) -> Response:
    """FR-60 with FR-AUTH-03 (only administrators when "only admin can delete" is on)."""
    company_reminders.delete_reminder(db, user, company_id, reminder_id, invites)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{company_id}/reminders/{reminder_id}/ics",
    response_class=Response,
    responses={200: {"content": {"text/calendar": {}}}},
)
def company_reminder_ics(
    company_id: int, reminder_id: int, db: DbSession, user: CurrentUser
) -> Response:
    """FR-62: calendar file of a reminder of a company the user can see."""
    content = company_reminders.export_ics(db, user, company_id, reminder_id)
    disposition = f'attachment; filename="promemoria-{reminder_id}.ics"'
    return Response(
        content=content,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": disposition, "Cache-Control": "no-store"},
    )


@router.get("/{company_id}/proposals")
def list_company_proposals(
    company_id: int, db: DbSession, user: CurrentUser
) -> list[CompanyProposalItem]:
    """FR-14 "Preventivi e ordini" tab (FR-40), newest first."""
    return company_proposals.list_proposals(db, user, company_id)


@router.post("/{company_id}/proposals", status_code=status.HTTP_201_CREATED)
def create_company_proposal(
    company_id: int, data: CompanyProposalWrite, db: DbSession, user: CurrentUser
) -> CompanyProposalItem:
    """FR-40; needs edit rights on the company (FR-AUTH-02). Sets the company active."""
    return company_proposals.create_proposal(db, user, company_id, data)


@router.put("/{company_id}/proposals/{proposal_id}")
def update_company_proposal(
    company_id: int,
    proposal_id: int,
    data: CompanyProposalWrite,
    db: DbSession,
    user: CurrentUser,
) -> CompanyProposalItem:
    """FR-40, FR-41: 409 `proposal_locked` once ordered or invoiced."""
    return company_proposals.update_proposal(db, user, company_id, proposal_id, data)


@router.get(
    "/{company_id}/proposals/{proposal_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def company_proposal_pdf(
    company_id: int,
    proposal_id: int,
    db: DbSession,
    user: CurrentUser,
    lang: PdfLanguage = "it",
) -> Response:
    """FR-40, FR-94: PDF of the proposal in Italian or English (FR-43: chosen by the user)."""
    pdf = proposal_pdf(db, user, company_id, proposal_id, lang)
    return Response(
        content=pdf.content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{pdf.filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.put("/{company_id}/proposals/{proposal_id}/status")
def change_company_proposal_status(
    company_id: int,
    proposal_id: int,
    data: ProposalStatusWrite,
    db: DbSession,
    user: CurrentUser,
) -> CompanyProposalItem:
    """FR-41: proposal -> order -> invoice; 409 `invalid_status_transition` otherwise."""
    return company_proposals.change_status(
        db, user, company_id, proposal_id, data.status, data.invoice
    )


@router.put("/{company_id}/proposals/{proposal_id}/invoice")
def set_company_proposal_invoice(
    company_id: int,
    proposal_id: int,
    data: InvoiceNumber,
    db: DbSession,
    user: CurrentUser,
) -> CompanyProposalItem:
    """FR-42: invoice number of an invoiced proposal; 409 `not_invoiced` otherwise."""
    return company_proposals.set_invoice_number(db, user, company_id, proposal_id, data.invoice)


@router.delete("/{company_id}/proposals/{proposal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_proposal(
    company_id: int, proposal_id: int, db: DbSession, user: CurrentUser
) -> Response:
    """FR-AUTH-03 (only administrators when "only admin can delete" is on)."""
    company_proposals.delete_proposal(db, user, company_id, proposal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{company_id}/attachments")
def list_attachments(company_id: int, db: DbSession, user: CurrentUser) -> list[AttachmentItem]:
    """FR-80 "Allegati" tab, newest first."""
    return attachments_service.list_attachments(db, user, company_id)


@router.post("/{company_id}/attachments", status_code=status.HTTP_201_CREATED)
def add_attachment(
    company_id: int, file: Annotated[UploadFile, File()], db: DbSession, user: CurrentUser
) -> AttachmentItem:
    """One file per request. 422 `empty_file`, `file_too_big`, `type_not_allowed`."""
    return attachments_service.add_attachment(db, user, company_id, file.filename or "", file.file)


@router.get("/{company_id}/attachments/{attachment_id}/file", response_class=FileResponse)
def download_attachment(
    company_id: int, attachment_id: int, db: DbSession, user: CurrentUser
) -> FileResponse:
    """Always a download, never shown by the browser (NFR-05)."""
    found = attachments_service.download(db, user, company_id, attachment_id)
    return FileResponse(
        found.path,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": found.content_disposition,
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/{company_id}/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(
    company_id: int, attachment_id: int, db: DbSession, user: CurrentUser
) -> None:
    attachments_service.delete_attachment(db, user, company_id, attachment_id)

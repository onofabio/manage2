from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbSession, require_admin
from app.schemas.settings import (
    GeneralSettings,
    LayoutRead,
    LayoutWrite,
    LookupItem,
    LookupItemWrite,
    LookupTable,
    MailServerRead,
    MailServerWrite,
    MessageSettings,
    PecServerRead,
    PecServerWrite,
    ProposalSettings,
    SettingsRead,
)
from app.services import lookups as lookups_service
from app.services import settings as settings_service
from app.services.proposal_pdf import PdfLanguage, sample_pdf

# Administrators only, like every endpoint of this router. Errors: 422 with `code` and `field`.
router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_admin)])


@router.get("")
def read_settings(db: DbSession) -> SettingsRead:
    """FR-90 ... FR-96b. The passwords are never returned."""
    return settings_service.read_all(db)


@router.put("/general")
def save_general(data: GeneralSettings, db: DbSession, user: CurrentUser) -> GeneralSettings:
    """FR-AUTH-03, FR-96, FR-96b."""
    return settings_service.save_general(db, user, data)


@router.put("/mail")
def save_mail(data: MailServerWrite, db: DbSession, user: CurrentUser) -> MailServerRead:
    """FR-90. `password`: null = unchanged, "" = removed."""
    return settings_service.save_mail(db, user, data)


@router.put("/pec")
def save_pec(data: PecServerWrite, db: DbSession, user: CurrentUser) -> PecServerRead:
    """FR-91."""
    return settings_service.save_pec(db, user, data)


@router.put("/proposals")
def save_proposals(data: ProposalSettings, db: DbSession, user: CurrentUser) -> ProposalSettings:
    """FR-92."""
    return settings_service.save_proposals(db, user, data)


@router.put("/invoices")
def save_invoices(data: MessageSettings, db: DbSession, user: CurrentUser) -> MessageSettings:
    """FR-93."""
    return settings_service.save_invoices(db, user, data)


@router.put("/layout")
def save_layout(data: LayoutWrite, db: DbSession, user: CurrentUser) -> LayoutRead:
    """FR-94."""
    return settings_service.save_layout(db, user, data)


@router.get("/layout/preview")
def layout_preview(db: DbSession, lang: Annotated[PdfLanguage, Query()] = "it") -> Response:
    """The saved layout on a sample proposal."""
    pdf = sample_pdf(db, lang)
    return Response(
        content=pdf.content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{pdf.filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/layout/logo")
def read_logo(db: DbSession) -> FileResponse:
    return FileResponse(
        settings_service.current_logo(db),
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.put("/layout/logo")
def save_logo(file: Annotated[UploadFile, File()], db: DbSession, user: CurrentUser) -> LayoutRead:
    """422 `invalid_logo` (not a PNG or JPEG), `logo_too_big`."""
    content = file.file.read(settings_service.LOGO_MAX_BYTES + 1)
    return settings_service.save_logo(db, user, content)


@router.delete("/layout/logo")
def delete_logo(db: DbSession, user: CurrentUser) -> LayoutRead:
    return settings_service.delete_logo(db, user)


@router.get("/tables/{table}")
def list_items(table: LookupTable, db: DbSession) -> list[LookupItem]:
    """FR-98, with the number of records that use each value."""
    return lookups_service.list_items(db, table)


@router.post("/tables/{table}", status_code=status.HTTP_201_CREATED)
def create_item(
    table: LookupTable, data: LookupItemWrite, db: DbSession, user: CurrentUser
) -> LookupItem:
    """409 `name_exists`; 422 `name_required`, `too_long`, `invalid_characters`."""
    return lookups_service.create_item(db, user, table, data)


@router.put("/tables/{table}/{item_id}")
def update_item(
    table: LookupTable, item_id: int, data: LookupItemWrite, db: DbSession, user: CurrentUser
) -> LookupItem:
    """A new legal status name is also written on the companies that use the old one."""
    return lookups_service.update_item(db, user, table, item_id, data)


@router.delete("/tables/{table}/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(table: LookupTable, item_id: int, db: DbSession, user: CurrentUser) -> Response:
    """409 `in_use`."""
    lookups_service.delete_item(db, user, table, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

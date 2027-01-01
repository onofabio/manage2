"""Export of the company list to CSV or Excel (FR-21)."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.visibility import company_visibility
from app.models.base import ENTITY_CUSTOMER
from app.models.customer import Customer
from app.models.history import History
from app.models.lookup import Referrer
from app.models.user import User
from app.repositories import companies as repo
from app.repositories import company_detail as company_repo
from app.schemas.company_export import CompanyExportRequest
from app.schemas.company_export import ExportField as F
from app.services import company_export_text as text
from app.services import export_files
from app.services.export_files import Value

# Read by the daily report. An export concerns no single company: id 0, as for the settings.
HISTORY_EXPORTED = "Exported companies"
# Asking for a way to reach the key contact brings its opt-out along (FR-35).
_NEEDS_OPT_OUT = {F.contact_email, F.contact_phone}
# Fields whose column in `customer` has another name.
_COLUMNS = {
    F.province: "country",
    F.nation: "state",
    F.province_operational: "country_operational",
    F.nation_operational: "state_operational",
    F.contact_last_name: "contact",
}


@dataclass(frozen=True)
class ExportFile:
    content: bytes
    media_type: str
    filename: str


def columns(requested: list[F]) -> list[F]:
    """The requested fields in the fixed order, without repetitions."""
    wanted = set(requested)
    if wanted & _NEEDS_OPT_OUT:
        wanted.add(F.contact_opt_out)
    return [field for field in F if field in wanted]


def _clean(value: object) -> str:
    """Empty for blank values and for "-", which the legacy app uses for "nothing"."""
    result = str(value or "")
    return "" if result.strip() in ("", "-") else result


@dataclass(frozen=True)
class _Context:
    locale: str
    referrers: dict[int, str]
    opt_outs: dict[int, bool]


def _value(field: F, row: tuple[Customer, int, int, int], context: _Context) -> Value:
    company, proposals, reminders, notes = row
    match field:
        case F.contact:
            parts = (_clean(company.contact_first_name), _clean(company.contact))
            return " ".join(part for part in parts if part)
        case F.type:
            return text.label(text.TYPES, _clean(company.type), context.locale)
        case F.status:
            return text.label(text.STATUSES, _clean(company.status), context.locale)
        case F.priority:
            return text.label(text.PRIORITIES, _clean(company.priority), context.locale)
        case F.active:
            return text.yes_no(bool(company.active), context.locale)
        case F.assigned_users:
            return ", ".join(company.assigned_users)
        case F.referrer:
            return context.referrers.get(company.referrer or 0, "")
        case F.contact_opt_out:
            if company.id not in context.opt_outs:
                return ""
            return text.yes_no(context.opt_outs[company.id], context.locale)
        case F.insert_datetime:
            return company.insert_datetime
        case F.last_update_datetime:
            return company.last_update_datetime
        case F.proposal_count:
            return proposals
        case F.note_count:
            return notes
        case F.reminder_count:
            return reminders
        case _:
            return _clean(getattr(company, _COLUMNS.get(field, field.value)))


def export_companies(
    db: Session, user: User, locale: str, request: CompanyExportRequest
) -> ExportFile:
    """The permission is checked by the endpoint; visibility here (FR-AUTH-01)."""
    visibility = company_visibility(user)
    fields = columns(request.fields)
    context = _Context(
        locale=locale,
        referrers={r.id: r.value for r in db.scalars(select(Referrer))},
        opt_outs=repo.key_contact_opt_outs(db, visibility) if F.contact_opt_out in fields else {},
    )
    rows = [
        [_value(field, row, context) for field in fields]
        for row in repo.all_companies(db, request, visibility)
    ]
    headers = [text.header(field, locale) for field in fields]
    name = text.file_name(locale)
    if request.format == "csv":
        content, media_type = export_files.to_csv(headers, rows), export_files.CSV_MEDIA_TYPE
    else:
        content = export_files.to_xlsx(headers, rows, name.capitalize())
        media_type = export_files.XLSX_MEDIA_TYPE

    now = now_local()
    company_repo.add_history(
        db,
        History(
            history_datetime=now,
            id_entity=0,
            entity_type=ENTITY_CUSTOMER,
            user=user.username,
            message=f"{HISTORY_EXPORTED}: {len(rows)} ({request.format})",
        ),
    )
    db.commit()
    return ExportFile(content, media_type, f"{name}-{now:%Y-%m-%d}.{request.format}")

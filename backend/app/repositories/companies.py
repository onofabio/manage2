from typing import Any

from sqlalchemy import ColumnElement, Select, and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.visibility import assigned_to
from app.models.activity import Note, Reminder
from app.models.base import ENTITY_CUSTOMER
from app.models.contact import Contact
from app.models.csv_list import split_csv
from app.models.customer import Customer
from app.models.proposal import Proposal
from app.schemas.company import CompanyListParams, CompanySortField


def _count(model: type[Proposal] | type[Note] | type[Reminder]) -> ColumnElement[int]:
    if model is Proposal:
        condition = Proposal.id_customer == Customer.id
    else:
        condition = and_(model.id_entity == Customer.id, model.entity_type == ENTITY_CUSTOMER)  # type: ignore[union-attr]
    if model is Reminder:
        condition = and_(condition, Reminder.state == 0)  # open only, as in the legacy app
    return select(func.count()).select_from(model).where(condition).scalar_subquery()


PROPOSAL_COUNT = _count(Proposal).label("proposal_count")
REMINDER_COUNT = _count(Reminder).label("reminder_count")
NOTE_COUNT = _count(Note).label("note_count")

_CONTACT = func.trim(
    func.concat(
        func.coalesce(Customer.contact_first_name, ""), " ", func.coalesce(Customer.contact, "")
    )
)

_SORT_COLUMNS: dict[CompanySortField, Any] = {
    CompanySortField.company: Customer.company,
    CompanySortField.contact: _CONTACT,
    CompanySortField.city: Customer.city,
    CompanySortField.province: Customer.country,
    CompanySortField.nation: Customer.state,
    CompanySortField.status: Customer.status,
    CompanySortField.priority: Customer.priority,
    CompanySortField.type: Customer.type,
    CompanySortField.assigned_users: Customer.assigned_user,
    CompanySortField.insert_datetime: Customer.insert_datetime,
    CompanySortField.proposal_count: PROPOSAL_COUNT,
}


def like_term(value: str) -> str:
    """LIKE pattern for "contains", with the wildcards of the user escaped."""
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _conditions(params: CompanyListParams) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if params.search and params.search.strip():
        term = like_term(params.search.strip())
        conditions.append(
            or_(
                Customer.vat.ilike(term),
                Customer.company.ilike(term),
                Customer.contact.ilike(term),
                Customer.contact_first_name.ilike(term),
                Customer.city.ilike(term),
                Customer.city_operational.ilike(term),
            )
        )
    if params.active is not None:
        conditions.append(Customer.active == (1 if params.active else 0))
    if params.type:
        conditions.append(Customer.type == params.type)
    if params.assigned_user:
        conditions.append(assigned_to(params.assigned_user))
    if params.priority:
        conditions.append(Customer.priority == params.priority)
    if params.status:
        conditions.append(Customer.status == params.status)
    if params.telephone:
        conditions.append(Customer.telephone.ilike(like_term(params.telephone.strip())))
    if params.vat:
        conditions.append(Customer.vat.ilike(like_term(params.vat.strip())))
    if params.referrer is not None:
        conditions.append(Customer.referrer == params.referrer)
    return conditions


def _filtered(
    params: CompanyListParams, visibility: ColumnElement[bool] | None
) -> list[ColumnElement[bool]]:
    conditions = _conditions(params)
    if visibility is not None:
        conditions.append(visibility)
    return conditions


def _sorted_query(
    params: CompanyListParams, conditions: list[ColumnElement[bool]]
) -> Select[Customer, int, int, int]:
    sort_column = _SORT_COLUMNS[params.sort]
    order = sort_column.desc() if params.direction == "desc" else sort_column.asc()
    return (
        select(Customer, PROPOSAL_COUNT, REMINDER_COUNT, NOTE_COUNT)
        .where(*conditions)
        .order_by(order, Customer.id.asc())
    )


def _rows(
    db: Session, query: Select[Customer, int, int, int]
) -> list[tuple[Customer, int, int, int]]:
    return [(c, int(p), int(r), int(n)) for c, p, r, n in db.execute(query).all()]


def list_companies(
    db: Session, params: CompanyListParams, visibility: ColumnElement[bool] | None
) -> tuple[list[tuple[Customer, int, int, int]], int]:
    conditions = _filtered(params, visibility)
    total = db.scalar(select(func.count()).select_from(Customer).where(*conditions)) or 0
    query = _sorted_query(params, conditions)
    page = query.offset((params.page - 1) * params.page_size).limit(params.page_size)
    return _rows(db, page), total


def all_companies(
    db: Session, params: CompanyListParams, visibility: ColumnElement[bool] | None
) -> list[tuple[Customer, int, int, int]]:
    """FR-21: same filters and order as the list, without pages."""
    return _rows(db, _sorted_query(params, _filtered(params, visibility)))


def key_contact_opt_outs(db: Session, visibility: ColumnElement[bool] | None) -> dict[int, bool]:
    """Company id -> opt-out of its key contact (FR-18)."""
    query = (
        select(Contact.id_customer, Contact.opt_out)
        .join(Customer, Customer.id == Contact.id_customer)
        .where(Contact.key_contact == 1)
        .order_by(Contact.id)
    )
    if visibility is not None:
        query = query.where(visibility)
    result: dict[int, bool] = {}
    for company_id, opt_out in db.execute(query).all():
        # More than one key contact in legacy data: one opt-out is enough.
        if company_id is not None:
            result[company_id] = result.get(company_id, False) or bool(opt_out)
    return result


def assigned_usernames(db: Session) -> set[str]:
    """Every username found in `customer.assignedUser`, also of users that no longer exist."""
    values = db.scalars(
        select(Customer.assigned_user).distinct().where(Customer.assigned_user.is_not(None))
    ).all()
    return {name for value in values for name in split_csv(value)}


def search_by_name(
    db: Session, search: str, condition: ColumnElement[bool] | None, limit: int
) -> list[Customer]:
    """Companies whose name contains the text; those that start with it come first."""
    query = select(Customer).where(Customer.company != "")
    if search:
        term = like_term(search)
        query = query.where(Customer.company.ilike(term)).order_by(
            Customer.company.ilike(term[1:]).desc()
        )
    if condition is not None:
        query = query.where(condition)
    return list(db.scalars(query.order_by(Customer.company, Customer.id).limit(limit)).all())

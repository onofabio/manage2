from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.visibility import can_edit_company, company_visibility
from app.models.lookup import CUSTOMER_PRIORITIES, CUSTOMER_STATUSES, CUSTOMER_TYPES, Referrer
from app.models.user import User
from app.repositories import companies as companies_repo
from app.repositories import users as users_repo
from app.schemas.common import Page
from app.schemas.company import (
    CompanyFilterOptions,
    CompanyListItem,
    CompanyListParams,
    ReferrerOption,
)


def list_companies(db: Session, user: User, params: CompanyListParams) -> Page[CompanyListItem]:
    """FR-10/11/12 with the visibility rule FR-AUTH-01."""
    rows, total = companies_repo.list_companies(db, params, company_visibility(user))
    items = [
        CompanyListItem(
            id=c.id,
            company=c.company,
            contact=" ".join(p for p in (c.contact_first_name, c.contact) if p and p.strip()),
            city=c.city,
            province=c.country,
            nation=c.state,
            status=c.status or "",
            priority=c.priority or "",
            type=c.type or "",
            active=bool(c.active),
            assigned_users=c.assigned_users,
            insert_datetime=c.insert_datetime,
            proposal_count=proposals,
            reminder_count=reminders,
            note_count=notes,
            can_edit=can_edit_company(user, c),
        )
        for c, proposals, reminders, notes in rows
    ]
    return Page(items=items, total=total, page=params.page, page_size=params.page_size)


def filter_options(db: Session, user: User) -> CompanyFilterOptions:
    referrers = db.scalars(select(Referrer).order_by(Referrer.value)).all()
    former_users: list[str] = []
    if user.is_administrator:
        users = users_repo.usernames(db)
        # Users removed from `users` but still assigned to companies stay filterable.
        # Compared ignoring case, as the latin1 collation of the legacy tables does.
        known = {name.casefold() for name in users}
        former = {n for n in companies_repo.assigned_usernames(db) if n.casefold() not in known}
        former_users = sorted(former, key=str.casefold)
    else:
        users = [user.username]
    return CompanyFilterOptions(
        types=list(CUSTOMER_TYPES),
        statuses=list(CUSTOMER_STATUSES),
        priorities=list(CUSTOMER_PRIORITIES),
        referrers=[ReferrerOption(id=r.id, value=r.value) for r in referrers],
        users=users,
        former_users=former_users,
    )

from typing import Any

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session

from app.core.visibility import assigned_to
from app.models.activity import Reminder
from app.models.customer import Customer
from app.models.user import User
from app.repositories.companies import like_term
from app.schemas.user_admin import UserListParams, UserSortField


def get_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def usernames(db: Session) -> list[str]:
    """Usernames of the users that can be assigned (the legacy `users` table has no active flag)."""
    return list(db.scalars(select(User.username).order_by(User.username)).all())


def existing_usernames(db: Session, names: list[str]) -> set[str]:
    return set(db.scalars(select(User.username).where(User.username.in_(names))).all())


_SORT_COLUMNS: dict[UserSortField, ColumnElement[Any]] = {
    UserSortField.username: User.username.expression,
    UserSortField.email: User.email.expression,
    UserSortField.role: func.coalesce(User.administrator, 0),
}


def list_users(db: Session, params: UserListParams) -> tuple[list[User], int]:
    """FR-97: search by username or email, filter by role."""
    conditions: list[ColumnElement[bool]] = []
    if params.search and params.search.strip():
        term = like_term(params.search.strip())
        conditions.append(or_(User.username.ilike(term), User.email.ilike(term)))
    if params.administrator is not None:
        flag = func.coalesce(User.administrator, 0)
        conditions.append(flag != 0 if params.administrator else flag == 0)
    total = db.scalar(select(func.count()).select_from(User).where(*conditions)) or 0
    column = _SORT_COLUMNS[params.sort]
    query = (
        select(User)
        .where(*conditions)
        .order_by(column.desc() if params.direction == "desc" else column.asc(), User.username)
        .offset((params.page - 1) * params.page_size)
        .limit(params.page_size)
    )
    return list(db.scalars(query).all()), total


def assigned_companies(db: Session, username: str) -> int:
    query = select(func.count()).select_from(Customer).where(assigned_to(username))
    return db.scalar(query) or 0


def open_reminder_assignees(db: Session, username: str) -> list[str | None]:
    """`users` column of every open reminder assigned to the user."""
    users = func.replace(func.coalesce(Reminder.users, ""), " ", "")
    query = select(Reminder.users).where(Reminder.state == 0, func.find_in_set(username, users) > 0)
    return list(db.scalars(query).all())

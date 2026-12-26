"""Users page (FR-97): list, create, update and delete, for administrators only; and the change
of one's own password (FR-05), for everybody.

The legacy application stays in use on the same table: usernames and passwords must work there
too, and the permissions of the features excluded from this application are left untouched.
"""

import re

from fastapi import HTTPException, status
from pydantic.networks import validate_email
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.permissions import ALL_PERMISSIONS
from app.core.security import hash_password, verify_password
from app.models.base import ENTITY_USER
from app.models.csv_list import split_csv
from app.models.history import History
from app.models.user import User
from app.repositories import users as repo
from app.schemas.auth import PasswordChange
from app.schemas.common import Page
from app.schemas.user_admin import (
    UserCreate,
    UserDeletionSummary,
    UserListItem,
    UserListParams,
    UserUpdate,
)

PASSWORD_MIN_LENGTH = 10
# Usernames end up in comma-separated columns and in notes.user / history.user (50 characters).
_USERNAME = re.compile(r"[A-Za-z0-9._@-]{1,50}")


def _error(status_code: int, code: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code})


def _unprocessable(code: str) -> HTTPException:
    return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, code)


def to_item(current: User, user: User) -> UserListItem:
    return UserListItem(
        id=user.id,
        username=user.username,
        email=user.email,
        is_administrator=user.is_administrator,
        is_superadmin=user.is_superadmin,
        perms=user.perms & ALL_PERMISSIONS,
        can_delete=user.id != current.id,
    )


def list_users(db: Session, current: User, params: UserListParams) -> Page[UserListItem]:
    users, total = repo.list_users(db, params)
    items = [to_item(current, user) for user in users]
    return Page(items=items, total=total, page=params.page, page_size=params.page_size)


def _checked_email(value: str) -> str:
    value = value.strip()
    if value:
        try:
            validate_email(value)
        except ValueError as error:
            raise _unprocessable("invalid_email") from error
        if not value.isascii():  # latin1 column
            raise _unprocessable("invalid_email")
    return value


def _password_hash(password: str) -> str:
    if len(password) < PASSWORD_MIN_LENGTH:
        raise _unprocessable("password_too_short")
    if "\\" in password:
        # The legacy login removes backslashes (stripslashes): the user could not enter there.
        raise _unprocessable("password_backslash")
    return hash_password(password)


def _apply(user: User, data: UserUpdate) -> None:
    if data.email.strip() != user.email:  # an odd address already in the database may stay
        user.email = _checked_email(data.email)
    if user.is_administrator and not data.is_administrator:
        # Otherwise the user would keep the right to delete records (FR-AUTH-03).
        user.superadmin = 0
    user.administrator = int(data.is_administrator)
    user.perms = (user.perms & ~ALL_PERMISSIONS) | (data.perms & ALL_PERMISSIONS)


def _add_history(db: Session, current: User, user_id: int, message: str) -> None:
    db.add(
        History(
            history_datetime=now_local(),
            id_entity=user_id,
            entity_type=ENTITY_USER,
            user=current.username,
            message=message,
        )
    )


def create_user(db: Session, current: User, data: UserCreate) -> UserListItem:
    username = data.username.strip()
    if not _USERNAME.fullmatch(username):
        raise _unprocessable("invalid_username")
    if repo.get_by_username(db, username) is not None:
        raise _error(status.HTTP_409_CONFLICT, "username_exists")
    user = User(
        username=username,
        email="",
        password=_password_hash(data.password),
        administrator=0,
        superadmin=0,
        perms=0,
    )
    _apply(user, data)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as error:  # created by someone else in the meantime
        db.rollback()
        raise _error(status.HTTP_409_CONFLICT, "username_exists") from error
    _add_history(db, current, user.id, f"Added user: {username}")
    db.commit()
    return to_item(current, user)


def change_own_password(db: Session, user: User, data: PasswordChange) -> None:
    """FR-05: for every user, who must know the current password."""
    if not verify_password(data.current_password, user.password):
        # Not 401, which means "no session" and sends the user back to the login page.
        raise _unprocessable("wrong_current_password")
    if data.new_password == data.current_password:
        raise _unprocessable("password_unchanged")
    user.password = _password_hash(data.new_password)
    _add_history(db, user, user.id, f"Changed password of user: {user.username}")
    db.commit()


def _load(db: Session, user_id: int) -> User:
    user = repo.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user_not_found")
    return user


def update_user(db: Session, current: User, user_id: int, data: UserUpdate) -> tuple[User, bool]:
    """Return the user and whether the password changed."""
    user = _load(db, user_id)
    if user.id == current.id and not data.is_administrator:
        # With `cannot_delete_self` it also guarantees that an administrator always remains.
        raise _error(status.HTTP_409_CONFLICT, "cannot_demote_self")
    changed = False
    if data.password:
        changed = not verify_password(data.password, user.password)
        user.password = _password_hash(data.password)
    _apply(user, data)
    _add_history(db, current, user.id, f"Updated user: {user.username}")
    if changed:
        _add_history(db, current, user.id, f"Changed password of user: {user.username}")
    db.commit()
    return user, changed


def _load_deletable(db: Session, current: User, user_id: int) -> User:
    user = _load(db, user_id)
    if user.id == current.id:
        raise _error(status.HTTP_409_CONFLICT, "cannot_delete_self")
    return user


def deletion_summary(db: Session, current: User, user_id: int) -> UserDeletionSummary:
    user = _load_deletable(db, current, user_id)
    others = {name.lower() for name in repo.usernames(db)} - {user.username.lower()}
    reminders = repo.open_reminder_assignees(db, user.username)
    return UserDeletionSummary(
        companies=repo.assigned_companies(db, user.username),
        open_reminders=len(reminders),
        unattended_reminders=sum(
            others.isdisjoint(name.lower() for name in split_csv(value)) for value in reminders
        ),
    )


def delete_user(db: Session, current: User, user_id: int) -> None:
    """Physical delete. Assignments, notes and history keep the username (FR-DATA-07)."""
    user = _load_deletable(db, current, user_id)
    _add_history(db, current, user.id, f"Deleted user: {user.username}")
    db.delete(user)
    db.commit()

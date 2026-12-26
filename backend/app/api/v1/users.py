from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import Auth, CurrentUser, DbSession, require_admin
from app.api.session import set_session_cookie
from app.schemas.common import Page
from app.schemas.user_admin import (
    UserCreate,
    UserDeletionSummary,
    UserListItem,
    UserListParams,
    UserUpdate,
)
from app.services import users as users_service

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(require_admin)])


@router.get("")
def list_users(
    params: Annotated[UserListParams, Query()], db: DbSession, user: CurrentUser
) -> Page[UserListItem]:
    """FR-97, administrators only like every endpoint of this router."""
    return users_service.list_users(db, user, params)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, db: DbSession, user: CurrentUser) -> UserListItem:
    """409 `username_exists`; 422 `invalid_username`, `invalid_email`, `password_too_short`,
    `password_backslash`."""
    return users_service.create_user(db, user, data)


@router.put("/{user_id}")
def update_user(
    user_id: int, data: UserUpdate, response: Response, db: DbSession, auth: Auth
) -> UserListItem:
    """Same errors as the creation, and 409 `cannot_demote_self`. A new password closes the open
    sessions of the user, except the one of the administrator who changes their own."""
    updated, password_changed = users_service.update_user(db, auth.user, user_id, data)
    if password_changed and updated.id == auth.user.id:
        set_session_cookie(response, updated, auth.locale)
    return users_service.to_item(auth.user, updated)


@router.get("/{user_id}/deletion-summary")
def deletion_summary(user_id: int, db: DbSession, user: CurrentUser) -> UserDeletionSummary:
    """NFR-16: what stays assigned to the user, for the confirmation."""
    return users_service.deletion_summary(db, user, user_id)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: DbSession, user: CurrentUser) -> Response:
    """409 `cannot_delete_self`."""
    users_service.delete_user(db, user, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import BackgroundTasks, Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.permissions import Permission
from app.core.security import decode_access_token, session_matches_password
from app.models.user import User
from app.repositories import settings as settings_repo
from app.repositories import users as users_repo
from app.services import mail, reminder_invites

DbSession = Annotated[Session, Depends(get_db)]


@dataclass
class AuthContext:
    user: User
    locale: str


def get_auth_context(
    db: DbSession,
    session_token: Annotated[str | None, Cookie(alias=get_settings().cookie_name)] = None,
) -> AuthContext:
    """FR-03: every protected endpoint needs a valid session."""
    decoded = decode_access_token(session_token) if session_token else None
    user = users_repo.get_by_id(db, decoded[0]) if decoded else None
    if user is None or decoded is None or not session_matches_password(decoded[2], user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not_authenticated")
    user.only_admin_can_delete = settings_repo.only_admin_can_delete(db)
    return AuthContext(user=user, locale=decoded[1])


Auth = Annotated[AuthContext, Depends(get_auth_context)]


def get_current_user(auth: Auth) -> User:
    return auth.user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if not user.is_administrator:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    return user


def require_permission(permission: Permission) -> Callable[[User], User]:
    def checker(user: CurrentUser) -> User:
        if not user.has_permission(permission):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
        return user

    return checker


def get_mail_connect(
    settings: Annotated[Settings, Depends(get_settings)],
) -> mail.Connect:
    return lambda: mail.smtp_connection(settings)


def get_invites(
    background: BackgroundTasks,
    settings: Annotated[Settings, Depends(get_settings)],
    connect: Annotated[mail.Connect, Depends(get_mail_connect)],
) -> reminder_invites.Invites:
    """FR-62: the invitations leave after the response."""
    return reminder_invites.Invites(
        settings,
        lambda messages: background.add_task(reminder_invites.deliver, connect, messages),
    )


Invites = Annotated[reminder_invites.Invites, Depends(get_invites)]

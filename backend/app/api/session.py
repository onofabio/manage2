from fastapi import Response

from app.core.config import get_settings
from app.core.security import create_access_token
from app.models.user import User


def set_session_cookie(response: Response, user: User, locale: str) -> None:
    """Open the session, or renew it after the user changed their own password (FR-97)."""
    settings = get_settings()
    response.set_cookie(
        key=settings.cookie_name,
        value=create_access_token(user.id, locale, user.password),
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )

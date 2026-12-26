from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import Auth, DbSession
from app.api.session import set_session_cookie
from app.core.config import get_settings
from app.schemas.auth import LoginRequest, PasswordChange
from app.schemas.user import UserRead
from app.services import auth as auth_service
from app.services import users as users_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(data: LoginRequest, response: Response, db: DbSession) -> UserRead:
    """FR-01: login with username and password, session kept in an HttpOnly cookie."""
    user = auth_service.authenticate(db, data.username, data.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")
    set_session_cookie(response, user, data.locale)
    return auth_service.to_read(db, user, data.locale)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """FR-02."""
    response.delete_cookie(get_settings().cookie_name)


@router.get("/me")
def me(db: DbSession, auth: Auth) -> UserRead:
    return auth_service.to_read(db, auth.user, auth.locale)


@router.put("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(data: PasswordChange, response: Response, db: DbSession, auth: Auth) -> None:
    """FR-05; 422 `wrong_current_password`, `password_unchanged`, `password_too_short`,
    `password_backslash`. The other sessions of the user are closed, this one is renewed."""
    users_service.change_own_password(db, auth.user, data)
    set_session_cookie(response, auth.user, auth.locale)

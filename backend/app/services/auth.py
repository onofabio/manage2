from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.user import User
from app.repositories import users as users_repo
from app.schemas.user import UserRead
from app.services.settings import menu_labels


def authenticate(db: Session, username: str, password: str) -> User | None:
    """FR-01: return the user if the credentials are valid."""
    user = users_repo.get_by_username(db, username)
    if user is None or not verify_password(password, user.password):
        return None
    return user


def to_read(db: Session, user: User, locale: str) -> UserRead:
    return UserRead.model_validate(
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_administrator": user.is_administrator,
            "is_superadmin": user.is_superadmin,
            "perms": user.perms,
            "locale": locale if locale in ("it", "en") else "it",
            "menu_labels": menu_labels(db),
        }
    )

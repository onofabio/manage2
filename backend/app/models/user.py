from sqlalchemy import Integer, String
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.core.permissions import Permission
from app.models.base import Base


class User(Base):
    """Table `users`. The password column holds the legacy MySQL PASSWORD() hash."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True)
    password: Mapped[str] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(150))
    administrator: Mapped[int | None] = mapped_column(TINYINT, server_default="1")
    perms: Mapped[int] = mapped_column(Integer, server_default="0")
    superadmin: Mapped[int | None] = mapped_column(TINYINT, server_default="0")

    # Not a column: the setting of FR-AUTH-03, loaded with the session (api/deps.py).
    only_admin_can_delete = True

    @property
    def is_administrator(self) -> bool:
        return bool(self.administrator)

    @property
    def is_superadmin(self) -> bool:
        return bool(self.superadmin)

    def has_permission(self, permission: Permission) -> bool:
        return self.is_administrator or bool(self.perms & permission)

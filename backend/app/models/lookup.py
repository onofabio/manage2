"""Small lookup tables used by the in-scope modules."""

from sqlalchemy import Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

# The legacy code reads customer types from a `customerTypes` table that does not exist in
# the database: the types are this fixed list (SPEC v0.6).
CUSTOMER_TYPES = ("customer", "lead", "prospect", "other")
CUSTOMER_PRIORITIES = ("High", "Normal", "Low")
CUSTOMER_STATUSES = (
    "To contact",
    "Contacted",
    "Contact in future",
    "Budgeted",
    "Closing",
    "Goal",
    "Lost",
    "Not interesting",
)


class Referrer(Base):
    __tablename__ = "referrers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    value: Mapped[str] = mapped_column(String(100))


class CustomerLegalStatus(Base):
    __tablename__ = "customerLegalStatus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(30))


class Setting(Base):
    """Table `settings`: key/value pairs by category. The table has no primary key; the
    unique `name` is used as identity by the ORM."""

    __tablename__ = "settings"
    __table_args__ = (UniqueConstraint("name", name="name"),)

    name: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(50))

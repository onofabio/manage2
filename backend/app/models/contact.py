from sqlalchemy import Integer, String, Text, text
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Contact(Base):
    """Table `contacts`. `idCustomer` = 0 means "no company" (no FK in the legacy DB).

    Visibility of a contact follows the assigned users of its company (the table has no
    assignedUser column).
    """

    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_customer: Mapped[int | None] = mapped_column("idCustomer", Integer, server_default="0")
    key_contact: Mapped[int | None] = mapped_column("keyContact", TINYINT, server_default="0")
    title: Mapped[str | None] = mapped_column(String(50), server_default=text("''"))
    first_name: Mapped[str | None] = mapped_column("firstName", String(50))
    last_name: Mapped[str | None] = mapped_column("lastName", String(100))
    role: Mapped[str | None] = mapped_column(String(100), server_default=text("''"))
    email: Mapped[str | None] = mapped_column(String(100))
    company: Mapped[str | None] = mapped_column(String(200))  # hidden (free text)
    address: Mapped[str | None] = mapped_column(String(200))  # hidden
    city: Mapped[str | None] = mapped_column(String(100))  # hidden
    zip: Mapped[str | None] = mapped_column(String(30))  # hidden
    state: Mapped[str | None] = mapped_column(String(50))  # hidden
    mobile: Mapped[str | None] = mapped_column(String(50))
    phone: Mapped[str | None] = mapped_column(String(100))
    first_contact: Mapped[str | None] = mapped_column("firstContact", String(10))  # hidden
    office_phone: Mapped[str | None] = mapped_column("officePhone", String(75))
    office_phone2: Mapped[str | None] = mapped_column("officePhone2", String(59))
    email2: Mapped[str | None] = mapped_column(String(100))
    website: Mapped[str | None] = mapped_column(String(100))
    note: Mapped[str | None] = mapped_column(Text)
    vip: Mapped[int | None] = mapped_column(TINYINT, server_default="0")  # hidden
    star: Mapped[int | None] = mapped_column(TINYINT, server_default="0")  # hidden
    module_events: Mapped[str | None] = mapped_column(Text)  # hidden, unused
    opt_out: Mapped[int | None] = mapped_column(TINYINT)

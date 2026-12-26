from datetime import datetime

from sqlalchemy import Index, Integer, String, Text, text
from sqlalchemy.dialects.mysql import TINYINT, TINYTEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.csv_list import join_csv, split_csv
from app.models.types import LegacyDateTime


class Customer(Base):
    """Table `customer` (Company in the SPEC).

    Every column of the legacy table is mapped, also the ones hidden in SPEC v0.3, so that
    the new application never loses data written by the legacy one. Hidden columns are
    marked "hidden" and must not be exposed by the API. NOT NULL columns without a default
    must be filled (with "" when empty) on insert.
    """

    __tablename__ = "customer"
    __table_args__ = (Index("company", "company"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assigned_user: Mapped[str | None] = mapped_column("assignedUser", TINYTEXT)
    insert_datetime: Mapped[datetime | None] = mapped_column("insertDateTime", LegacyDateTime)
    last_update_datetime: Mapped[datetime | None] = mapped_column(
        "lastUpdateDateTime", LegacyDateTime
    )
    active: Mapped[int | None] = mapped_column(TINYINT, server_default="1")
    type: Mapped[str | None] = mapped_column(String(50), server_default="other")
    status: Mapped[str | None] = mapped_column(String(50), server_default=text("''"))
    priority: Mapped[str | None] = mapped_column(String(50), server_default="Normal")
    company: Mapped[str] = mapped_column(String(255))
    # Registered office
    address: Mapped[str | None] = mapped_column(Text)
    zip: Mapped[str] = mapped_column(String(5))
    city: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(50))  # province
    state: Mapped[str] = mapped_column(String(100))  # nation
    is_foreign: Mapped[int] = mapped_column("isForeign", TINYINT, server_default="0")  # hidden
    telephone: Mapped[str] = mapped_column(String(20))
    fax: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(255))
    pec: Mapped[str | None] = mapped_column(String(100))
    # Operational headquarters
    address_operational: Mapped[str] = mapped_column(String(250))
    zip_operational: Mapped[str] = mapped_column(String(10))
    city_operational: Mapped[str] = mapped_column(String(100))
    country_operational: Mapped[str] = mapped_column(String(100))
    state_operational: Mapped[str] = mapped_column(String(100))
    telephone_operational: Mapped[str] = mapped_column(String(50))
    fax_operational: Mapped[str] = mapped_column(String(50))
    email_operational: Mapped[str] = mapped_column(String(100))
    pec_operational: Mapped[str] = mapped_column(String(100))
    # Tax data and web
    vat: Mapped[str] = mapped_column(String(20))
    cf: Mapped[str] = mapped_column(String(20))
    url: Mapped[str] = mapped_column(String(255))
    # Key contact (denormalised copy, see SPEC FR-18)
    contact_title: Mapped[str | None] = mapped_column("contactTitle", String(50))
    contact: Mapped[str] = mapped_column(String(255))  # key contact last name
    contact_first_name: Mapped[str | None] = mapped_column("contactFirstName", String(255))
    contact_role: Mapped[str | None] = mapped_column("contactRole", String(100))
    contact_email: Mapped[str] = mapped_column("contactEmail", String(255))
    contact_phone: Mapped[str | None] = mapped_column("contactPhone", String(20))
    language: Mapped[str | None] = mapped_column(String(10))  # hidden
    # Bank details: hidden
    bank: Mapped[str | None] = mapped_column(String(50))
    bank_branch: Mapped[str | None] = mapped_column("bankBranch", String(100))
    iban: Mapped[str | None] = mapped_column(String(50))
    swift: Mapped[str | None] = mapped_column(String(50))
    account_owner: Mapped[str | None] = mapped_column("accountOwner", String(250))
    referrer: Mapped[int | None] = mapped_column(Integer)  # referrers.id, no FK in the legacy DB
    industries: Mapped[str | None] = mapped_column(TINYTEXT)  # hidden
    categories: Mapped[str | None] = mapped_column(TINYTEXT)  # hidden
    activities: Mapped[str | None] = mapped_column(TINYTEXT)  # hidden
    products: Mapped[str | None] = mapped_column(TINYTEXT)  # hidden
    notes: Mapped[str | None] = mapped_column(TINYTEXT)
    legal_status: Mapped[str | None] = mapped_column(
        "legalStatus", String(30), server_default=text("''")
    )
    id_fatture_in_cloud: Mapped[int | None] = mapped_column("idFattureInCloud", Integer)  # hidden
    reliability_color: Mapped[str | None] = mapped_column("reliabilityColor", String(255))  # hidden
    employees: Mapped[str | None] = mapped_column(String(255))
    revenue: Mapped[str | None] = mapped_column(String(255))
    balance_sheet: Mapped[str | None] = mapped_column("balanceSheet", String(255))  # hidden
    budget_update: Mapped[str | None] = mapped_column("budgetUpdate", String(255))  # hidden
    autonomy: Mapped[str | None] = mapped_column(String(255))  # hidden
    owned_by: Mapped[str | None] = mapped_column("ownedBy", String(255))  # hidden
    owned_in: Mapped[str | None] = mapped_column("ownedIn", String(255))  # hidden
    manually_last_update: Mapped[datetime | None] = mapped_column(
        "manuallyLastUpdate", LegacyDateTime
    )  # hidden
    send_fax_time: Mapped[str | None] = mapped_column("sendFaxTime", String(255))  # hidden
    reliability: Mapped[str | None] = mapped_column(String(255))  # hidden

    @property
    def assigned_users(self) -> list[str]:
        return split_csv(self.assigned_user)

    @assigned_users.setter
    def assigned_users(self, usernames: list[str]) -> None:
        self.assigned_user = join_csv(usernames)

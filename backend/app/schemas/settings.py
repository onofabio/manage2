"""Schemas of the settings page (FR-90 ... FR-98), reserved to administrators."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class MenuLabels(BaseModel):
    """FR-96: names of the menu items; "" = standard name."""

    companies: str = Field("", max_length=30)
    contacts: str = Field("", max_length=30)
    proposals: str = Field("", max_length=30)


class GeneralSettings(BaseModel):
    only_admin_can_delete: bool
    menu_labels: MenuLabels
    report_recipients: list[str] = Field(max_length=20)


class ServerBase(BaseModel):
    host: str = Field("", max_length=255)
    port: int | None = Field(None, ge=1, le=65535)
    username: str = Field("", max_length=255)


class MailServer(ServerBase):
    ssl: bool = False


class MailServerRead(MailServer):
    """The password never leaves the backend: only whether there is one."""

    has_password: bool


class MailServerWrite(MailServer):
    # None = unchanged, "" = removed.
    password: str | None = Field(None, max_length=255, repr=False)


class PecServer(ServerBase):
    """The certified email always uses SSL, as in the legacy app."""

    from_email: str = Field("", max_length=255)


class PecServerRead(PecServer):
    has_password: bool


class PecServerWrite(PecServer):
    password: str | None = Field(None, max_length=255, repr=False)


class MessageSettings(BaseModel):
    """Sender and texts of the emails that carry an invoice (FR-93)."""

    from_name: str = Field("", max_length=100)
    from_email: str = Field("", max_length=255)
    subject_it: str = Field("", max_length=200)
    body_it: str = Field("", max_length=30000)
    subject_en: str = Field("", max_length=200)
    body_en: str = Field("", max_length=30000)


class ProposalSettings(MessageSettings):
    """FR-92. The mode only matters in the legacy app: this one always generates the PDF."""

    mode: Literal["GENERATED", "FROM_FILE"] = "GENERATED"


class LayoutColours(BaseModel):
    header1_bg: str = Field(max_length=7)
    header1_fg: str = Field(max_length=7)
    header2_bg: str = Field(max_length=7)
    header2_fg: str = Field(max_length=7)
    items_bg: str = Field(max_length=7)
    items_fg: str = Field(max_length=7)
    footer_bg: str = Field(max_length=7)
    footer_fg: str = Field(max_length=7)


class LayoutWrite(BaseModel):
    colours: LayoutColours
    footer_text: str = Field("", max_length=1000)


class LayoutRead(LayoutWrite):
    default_colours: LayoutColours
    has_logo: bool
    # The logo was uploaded here, so it can be removed; otherwise it is the legacy one.
    own_logo: bool


class SettingsRead(BaseModel):
    general: GeneralSettings
    mail: MailServerRead
    pec: PecServerRead
    proposals: ProposalSettings
    invoices: MessageSettings
    layout: LayoutRead


class LookupTable(StrEnum):
    """FR-98: tables of the choices offered by the forms."""

    legal_statuses = "legal-statuses"
    referrers = "referrers"
    note_types = "note-types"
    reminder_types = "reminder-types"
    products = "products"


class LookupItemWrite(BaseModel):
    """`name` is the code for the products, the only ones with a description."""

    name: str = Field(max_length=250)
    description: str = Field("", max_length=250)


class LookupItem(LookupItemWrite):
    id: int
    # Records that use the value.
    usage: int
    can_delete: bool

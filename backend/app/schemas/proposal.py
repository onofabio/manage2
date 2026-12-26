from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

# `proposal.description`, `paymentDetails` and `notes` are TEXT columns of a latin1 table.
PROPOSAL_TEXT_MAX = 65535
# `proposalItems.code` is VARCHAR(20), `proposalItems.description` VARCHAR(255).
ITEM_CODE_MAX = 20
ITEM_DESCRIPTION_MAX = 255
# `proposalItems.amount` and `discount` are FLOAT(10,2).
AMOUNT_MAX = Decimal("99999999.99")
ITEMS_MAX = 100
# `proposal.invoice` is VARCHAR(10).
INVOICE_NUMBER_MAX = 10


class ProposalProductOption(BaseModel):
    """Row of the `proposalProducts` catalogue (FR-46)."""

    id: int
    code: str
    description: str


class ProposalItemRead(BaseModel):
    code: str
    description: str
    amount: Decimal
    discount: Decimal


class CompanyProposalItem(BaseModel):
    """Proposal of the "Preventivi e ordini" tab (FR-14, FR-40). `total` = amounts - discounts."""

    id: int
    status: str
    insert_date: date | None
    order_date: date | None
    invoice_date: date | None
    description: str
    payment_details: str
    notes: str
    invoice: str
    invoice_name: str
    items: list[ProposalItemRead]
    amount: Decimal
    discount: Decimal
    total: Decimal


def _strip(value: str) -> str:
    return value.strip()


class ProposalItemWrite(BaseModel):
    code: str = Field(default="", max_length=ITEM_CODE_MAX)
    description: str = Field(max_length=ITEM_DESCRIPTION_MAX)
    amount: Decimal = Field(ge=0, le=AMOUNT_MAX, decimal_places=2)
    discount: Decimal = Field(default=Decimal("0"), ge=0, le=AMOUNT_MAX, decimal_places=2)

    _clean_code = field_validator("code")(_strip)

    @field_validator("description")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("required")
        return value

    @model_validator(mode="after")
    def _discount_within_amount(self) -> "ProposalItemWrite":
        if self.discount > self.amount:
            raise ValueError("discount_exceeds_amount")
        return self


class CompanyProposalWrite(BaseModel):
    """Editable fields of a proposal in GENERATED mode (FR-40). Items replace the stored ones."""

    description: str = Field(default="", max_length=PROPOSAL_TEXT_MAX)
    payment_details: str = Field(default="", max_length=PROPOSAL_TEXT_MAX)
    notes: str = Field(default="", max_length=PROPOSAL_TEXT_MAX)
    items: list[ProposalItemWrite] = Field(min_length=1, max_length=ITEMS_MAX)

    _clean = field_validator("description", "payment_details", "notes")(_strip)


class InvoiceNumber(BaseModel):
    invoice: str = Field(default="", max_length=INVOICE_NUMBER_MAX)

    _clean = field_validator("invoice")(_strip)


class ProposalStatusWrite(BaseModel):
    """FR-41: next step of the lifecycle; the invoice number can be given with "invoice"."""

    status: Literal["order", "invoice"]
    invoice: str | None = Field(default=None, max_length=INVOICE_NUMBER_MAX)

    @field_validator("invoice")
    @classmethod
    def _clean_invoice(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

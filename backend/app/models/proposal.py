from datetime import date
from decimal import Decimal

from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.types import LegacyDate

PROPOSAL_STATUSES = ("proposal", "order", "invoice")


class Proposal(Base):
    """Table `proposal`. Status flow: proposal -> order -> invoice (SPEC FR-41)."""

    __tablename__ = "proposal"
    __table_args__ = (Index("idCustomer", "idCustomer"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_customer: Mapped[int | None] = mapped_column(
        "idCustomer",
        Integer,
        ForeignKey("customer.id", name="proposal_ibfk_1", ondelete="CASCADE", onupdate="NO ACTION"),
    )
    insert_date: Mapped[date | None] = mapped_column("insertDate", LegacyDate)
    order_date: Mapped[date | None] = mapped_column("orderDate", LegacyDate)
    invoice_date: Mapped[date | None] = mapped_column("invoiceDate", LegacyDate)
    status: Mapped[str | None] = mapped_column(String(20))
    notes: Mapped[str | None] = mapped_column(Text)
    payment_details: Mapped[str | None] = mapped_column("paymentDetails", Text)
    description: Mapped[str | None] = mapped_column(Text)
    invoice: Mapped[str | None] = mapped_column(String(10))  # invoice number
    invoice_name: Mapped[str | None] = mapped_column("invoiceName", String(100))

    items: Mapped[list["ProposalItem"]] = relationship(
        back_populates="proposal", cascade="all, delete-orphan", passive_deletes=True
    )


class ProposalItem(Base):
    """Table `proposalItems`. Amounts are FLOAT(10,2) in the DB, read as Decimal."""

    __tablename__ = "proposalItems"
    __table_args__ = (Index("idProposal", "idProposal"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_proposal: Mapped[int] = mapped_column(
        "idProposal",
        Integer,
        ForeignKey(
            "proposal.id", name="proposalItems_ibfk_1", ondelete="CASCADE", onupdate="NO ACTION"
        ),
    )
    code: Mapped[str | None] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(String(255))
    amount: Mapped[Decimal] = mapped_column(
        Float(precision=10, asdecimal=True, decimal_return_scale=2)
    )
    discount: Mapped[Decimal] = mapped_column(
        Float(precision=10, asdecimal=True, decimal_return_scale=2), server_default="0.00"
    )

    proposal: Mapped[Proposal] = relationship(back_populates="items")


class ProposalProduct(Base):
    """Table `proposalProducts`: catalogue of codes for proposal items (FR-46)."""

    __tablename__ = "proposalProducts"
    __table_args__ = (Index("code", "code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(250))

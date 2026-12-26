"""Company page, "Preventivi e ordini" tab: list, create, update, move along the lifecycle and
delete the proposals of a company (FR-40, FR-41, FR-42, FR-46)."""

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.visibility import can_delete_company_records
from app.models.base import ENTITY_CUSTOMER, ENTITY_PROPOSAL
from app.models.customer import Customer
from app.models.history import History
from app.models.proposal import Proposal, ProposalItem
from app.models.user import User
from app.repositories import company_detail as company_repo
from app.repositories import proposals as repo
from app.repositories import related as related_repo
from app.schemas.proposal import (
    CompanyProposalItem,
    CompanyProposalWrite,
    ProposalItemRead,
    ProposalProductOption,
)
from app.services.company_detail import load_editable, load_visible

STATUS_PROPOSAL = "proposal"
STATUS_ORDER = "order"
STATUS_INVOICE = "invoice"
# FR-41: the only allowed step from each status.
NEXT_STATUS = {STATUS_PROPOSAL: STATUS_ORDER, STATUS_ORDER: STATUS_INVOICE}

# Legacy history messages (crm-php classes/Proposal.php), read by the daily report with the
# id of the PROPOSAL and entityType PROPOSAL.
HISTORY_CHANGE_STATUS = "Change status to: "
HISTORY_SET_INVOICE_NUMBER = "Set invoice number: "
# Not written by the legacy app; FR-DATA-05 asks for them. "Deleted proposal" stores the id of
# the company (entityType CUSTOMER): the daily report could not load a deleted proposal.
HISTORY_PROPOSAL_ADDED = "Added proposal"
HISTORY_PROPOSAL_UPDATED = "Updated proposal"
HISTORY_PROPOSAL_DELETED = "Deleted proposal"

ZERO = Decimal("0.00")


def products(db: Session) -> list[ProposalProductOption]:
    return [
        ProposalProductOption(id=p.id, code=p.code, description=p.description)
        for p in repo.products(db)
    ]


def _money(value: Decimal | float | None) -> Decimal:
    return Decimal(str(value or 0)).quantize(ZERO)


def to_read(proposal: Proposal) -> CompanyProposalItem:
    items = [
        ProposalItemRead(
            code=i.code or "",
            description=i.description,
            amount=_money(i.amount),
            discount=_money(i.discount),
        )
        for i in sorted(proposal.items, key=lambda i: i.id or 0)
    ]
    amount = sum((i.amount for i in items), ZERO)
    discount = sum((i.discount for i in items), ZERO)
    return CompanyProposalItem(
        id=proposal.id,
        status=proposal.status or "",
        insert_date=proposal.insert_date,
        order_date=proposal.order_date,
        invoice_date=proposal.invoice_date,
        description=proposal.description or "",
        payment_details=proposal.payment_details or "",
        notes=proposal.notes or "",
        invoice=proposal.invoice or "",
        invoice_name=proposal.invoice_name or "",
        items=items,
        amount=amount,
        discount=discount,
        total=amount - discount,
    )


def _history(db: Session, entity_id: int, entity_type: str, user: User, message: str) -> None:
    company_repo.add_history(
        db,
        History(
            history_datetime=now_local(),
            id_entity=entity_id,
            entity_type=entity_type,
            user=user.username,
            message=message,
        ),
    )


def _load(db: Session, company_id: int, proposal_id: int) -> Proposal:
    proposal = repo.get_for_company(db, company_id, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="proposal_not_found")
    return proposal


def _conflict(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"code": code})


def _apply(company: Customer, proposal: Proposal, data: CompanyProposalWrite) -> None:
    proposal.description = data.description
    proposal.payment_details = data.payment_details
    proposal.notes = data.notes
    # As in the legacy app, saving replaces all the items.
    proposal.items = [
        ProposalItem(code=i.code, description=i.description, amount=i.amount, discount=i.discount)
        for i in data.items
    ]
    company.active = 1  # FR-DATA-03


def list_proposals(db: Session, user: User, company_id: int) -> list[CompanyProposalItem]:
    """Proposals follow the visibility of their company (SPEC 4.2, FR-AUTH-01)."""
    load_visible(db, user, company_id)
    return [to_read(p) for p in repo.list_for_company(db, company_id)]


def create_proposal(
    db: Session, user: User, company_id: int, data: CompanyProposalWrite
) -> CompanyProposalItem:
    company = load_editable(db, user, company_id)
    proposal = Proposal(
        id_customer=company.id, insert_date=now_local().date(), status=STATUS_PROPOSAL
    )
    _apply(company, proposal, data)
    db.add(proposal)
    db.flush()
    _history(db, proposal.id, ENTITY_PROPOSAL, user, HISTORY_PROPOSAL_ADDED)
    db.commit()
    return to_read(proposal)


def update_proposal(
    db: Session, user: User, company_id: int, proposal_id: int, data: CompanyProposalWrite
) -> CompanyProposalItem:
    """FR-41: only a proposal still in the "proposal" status can be changed."""
    company = load_editable(db, user, company_id)
    proposal = _load(db, company.id, proposal_id)
    if proposal.status != STATUS_PROPOSAL:
        raise _conflict("proposal_locked")
    _apply(company, proposal, data)
    db.flush()
    _history(db, proposal.id, ENTITY_PROPOSAL, user, HISTORY_PROPOSAL_UPDATED)
    db.commit()
    return to_read(proposal)


def _set_invoice_number(db: Session, user: User, proposal: Proposal, number: str) -> None:
    if (proposal.invoice or "") != number:
        proposal.invoice = number
        _history(db, proposal.id, ENTITY_PROPOSAL, user, HISTORY_SET_INVOICE_NUMBER + number)


def change_status(
    db: Session,
    user: User,
    company_id: int,
    proposal_id: int,
    next_status: str,
    invoice: str | None,
) -> CompanyProposalItem:
    """FR-41 / AC-41: proposal -> order (orderDate = today) -> invoice (invoiceDate = today)."""
    company = load_editable(db, user, company_id)
    proposal = _load(db, company.id, proposal_id)
    if NEXT_STATUS.get(proposal.status or "") != next_status:
        raise _conflict("invalid_status_transition")
    today = now_local().date()
    proposal.status = next_status
    if next_status == STATUS_ORDER:
        proposal.order_date = today
    else:
        proposal.invoice_date = today
    _history(db, proposal.id, ENTITY_PROPOSAL, user, HISTORY_CHANGE_STATUS + next_status)
    if next_status == STATUS_INVOICE and invoice is not None:
        _set_invoice_number(db, user, proposal, invoice)
    db.commit()
    return to_read(proposal)


def set_invoice_number(
    db: Session, user: User, company_id: int, proposal_id: int, number: str
) -> CompanyProposalItem:
    """FR-42 / AC-42: the invoice number of an invoiced proposal."""
    company = load_editable(db, user, company_id)
    proposal = _load(db, company.id, proposal_id)
    if proposal.status != STATUS_INVOICE:
        raise _conflict("not_invoiced")
    _set_invoice_number(db, user, proposal, number)
    db.commit()
    return to_read(proposal)


def delete_proposal(db: Session, user: User, company_id: int, proposal_id: int) -> None:
    """FR-AUTH-03: physical delete in any status; items go with the FK, notes and reminders of
    the proposal in the same transaction (FR-DATA-06)."""
    company = load_visible(db, user, company_id)
    if not can_delete_company_records(user, company):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    proposal = _load(db, company.id, proposal_id)
    related_repo.delete_related(db, ENTITY_PROPOSAL, proposal.id)
    db.delete(proposal)
    _history(db, company.id, ENTITY_CUSTOMER, user, HISTORY_PROPOSAL_DELETED)
    db.commit()

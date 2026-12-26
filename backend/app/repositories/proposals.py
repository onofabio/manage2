from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.proposal import Proposal, ProposalProduct


def products(db: Session) -> list[ProposalProduct]:
    query = select(ProposalProduct).order_by(ProposalProduct.code, ProposalProduct.id)
    return list(db.scalars(query).all())


def list_for_company(db: Session, company_id: int) -> list[Proposal]:
    """Proposals of a company with their items, newest first (legacy order)."""
    query = (
        select(Proposal)
        .options(selectinload(Proposal.items))
        .where(Proposal.id_customer == company_id)
        .order_by(Proposal.insert_date.desc(), Proposal.id.desc())
    )
    return list(db.scalars(query).all())


def get_for_company(db: Session, company_id: int, proposal_id: int) -> Proposal | None:
    proposal = db.get(Proposal, proposal_id)
    if proposal is None or proposal.id_customer != company_id:
        return None
    return proposal

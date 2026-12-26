from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.proposal import ProposalProductOption
from app.services import company_proposals

router = APIRouter(prefix="/proposals", tags=["proposals"])


@router.get("/products")
def proposal_products(db: DbSession, _user: CurrentUser) -> list[ProposalProductOption]:
    """Catalogue of `proposalProducts` for the items of the proposal form (FR-46)."""
    return company_proposals.products(db)

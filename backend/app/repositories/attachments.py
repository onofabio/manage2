"""Queries on `attachments` (FR-80). Rows of a company have entityType CUSTOMER."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.activity import Attachment
from app.models.base import ENTITY_CUSTOMER
from app.repositories.related import of_company


def list_for_company(db: Session, company_id: int) -> Sequence[Attachment]:
    return db.scalars(
        select(Attachment)
        .where(Attachment.entity_type == ENTITY_CUSTOMER, Attachment.id_entity == company_id)
        .order_by(Attachment.insert_datetime.desc(), Attachment.id.desc())
    ).all()


def get_for_company(db: Session, company_id: int, attachment_id: int) -> Attachment | None:
    return db.scalar(
        select(Attachment).where(
            Attachment.id == attachment_id,
            Attachment.entity_type == ENTITY_CUSTOMER,
            Attachment.id_entity == company_id,
        )
    )


def paths_of_company(db: Session, company_id: int) -> set[str]:
    """Stored names of everything that goes away with the company (FR-19)."""
    return set(db.scalars(select(Attachment.path).where(of_company(Attachment, company_id))))


def is_used(db: Session, path: str) -> bool:
    return db.scalar(select(Attachment.id).where(Attachment.path == path).limit(1)) is not None

"""Notes, reminders and attachments hang from (entityType, idEntity) without a foreign key, so
whoever deletes the parent deletes them too, in the same transaction (FR-DATA-06)."""

from sqlalchemy import ColumnElement, Select, and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.models.activity import Attachment, Note, Reminder
from app.models.base import ENTITY_CONTACT, ENTITY_CUSTOMER, ENTITY_PROPOSAL
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.proposal import Proposal

RELATED_MODELS = (Note, Reminder, Attachment)
type RelatedModel = type[Note] | type[Reminder] | type[Attachment]


def delete_related(db: Session, entity_type: str, entity_id: int) -> None:
    """Rows of a single record."""
    for model in RELATED_MODELS:
        db.execute(
            delete(model).where(model.entity_type == entity_type, model.id_entity == entity_id)
        )


def _contact_ids(company_id: int) -> Select[int]:
    return select(Contact.id).where(Contact.id_customer == company_id)


def _proposal_ids(company_id: int) -> Select[int]:
    return select(Proposal.id).where(Proposal.id_customer == company_id)


def _of_company(model: RelatedModel, company_id: int) -> ColumnElement[bool]:
    """Rows of the company, of its contacts and of its proposals."""
    return or_(
        and_(model.entity_type == ENTITY_CUSTOMER, model.id_entity == company_id),
        and_(model.entity_type == ENTITY_CONTACT, model.id_entity.in_(_contact_ids(company_id))),
        and_(model.entity_type == ENTITY_PROPOSAL, model.id_entity.in_(_proposal_ids(company_id))),
    )


def company_totals(db: Session, company_id: int) -> dict[str, int]:
    """Everything that goes away with the company (FR-19), closed reminders included."""

    def count(model: type, condition: ColumnElement[bool]) -> int:
        return db.scalar(select(func.count()).select_from(model).where(condition)) or 0

    in_company = Proposal.id_customer == company_id
    return {
        "contacts": count(Contact, Contact.id_customer == company_id),
        "proposals": count(Proposal, in_company),
        "orders_and_invoices": count(
            Proposal, and_(in_company, Proposal.status.in_(("order", "invoice")))
        ),
        "notes": count(Note, _of_company(Note, company_id)),
        "reminders": count(Reminder, _of_company(Reminder, company_id)),
        "attachments": count(Attachment, _of_company(Attachment, company_id)),
    }


def delete_company(db: Session, company: Customer) -> None:
    """FR-19: the company with everything linked to it. Proposals and their items go with the
    foreign keys; the rest first, while the contacts and the proposals still exist."""
    for model in RELATED_MODELS:
        db.execute(
            delete(model)
            .where(_of_company(model, company.id))
            .execution_options(synchronize_session=False)
        )
    db.execute(
        delete(Contact)
        .where(Contact.id_customer == company.id)
        .execution_options(synchronize_session=False)
    )
    db.delete(company)

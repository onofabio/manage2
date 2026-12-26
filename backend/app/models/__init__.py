"""Import every model here so that Alembic and the schema test can see it."""

from app.models.activity import Attachment, Note, NoteType, Reminder, ReminderType
from app.models.base import Base
from app.models.contact import Contact
from app.models.customer import Customer
from app.models.history import History
from app.models.lookup import CustomerLegalStatus, Referrer, Setting
from app.models.proposal import Proposal, ProposalItem, ProposalProduct
from app.models.user import User

__all__ = [
    "Attachment",
    "Base",
    "Contact",
    "Customer",
    "CustomerLegalStatus",
    "History",
    "Note",
    "NoteType",
    "Proposal",
    "ProposalItem",
    "ProposalProduct",
    "Referrer",
    "Reminder",
    "ReminderType",
    "Setting",
    "User",
]

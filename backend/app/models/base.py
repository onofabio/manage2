from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base for the models.

    The models map the tables of the legacy database AS THEY ARE (SPEC section 4, v0.6):
    same table and column names, types, nullability and defaults. Python attributes use
    snake_case and name the legacy column explicitly. Never change a table from here
    without an Alembic migration agreed in the SPEC.
    """


# Values stored in the polymorphic `entityType` columns (notes, reminders, attachments, history).
ENTITY_CUSTOMER = "CUSTOMER"
ENTITY_CONTACT = "CONTACT"
ENTITY_PROPOSAL = "PROPOSAL"
ENTITY_USER = "USER"  # history only
ENTITY_SETTINGS = "SETTINGS"  # history only

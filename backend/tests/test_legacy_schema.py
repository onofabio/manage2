"""The SQLAlchemy models must match the legacy tables exactly (SPEC v0.6: same tables)."""

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection

from app.models import Base


def _include(obj, name, type_, reflected, compare_to):  # type: ignore[no-untyped-def]
    return not (type_ == "table" and reflected and compare_to is None)


def test_models_match_legacy_schema(connection: Connection) -> None:
    context = MigrationContext.configure(
        connection,
        opts={"compare_type": True, "compare_server_default": True, "include_object": _include},
    )
    diff = compare_metadata(context, Base.metadata)
    assert diff == [], f"Models differ from the legacy schema: {diff}"


def test_zero_dates_are_read_as_none(db) -> None:  # type: ignore[no-untyped-def]
    """The legacy DB contains '0000-00-00' dates in `proposal`: they must read as None."""
    from sqlalchemy import select, text

    from app.models import Customer, Proposal

    db.execute(text("SET SESSION sql_mode=''"))
    customer = Customer(
        company="ACME",
        zip="",
        city="",
        country="",
        state="",
        telephone="",
        email="",
        address_operational="",
        zip_operational="",
        city_operational="",
        country_operational="",
        state_operational="",
        telephone_operational="",
        fax_operational="",
        email_operational="",
        pec_operational="",
        vat="",
        cf="",
        url="",
        contact="",
        contact_email="",
    )
    db.add(customer)
    db.flush()
    db.execute(
        text(
            "INSERT INTO proposal (idCustomer, insertDate, orderDate)"
            " VALUES (:c, '2020-04-17', '0000-00-00')"
        ),
        {"c": customer.id},
    )
    proposal = db.scalars(select(Proposal).where(Proposal.id_customer == customer.id)).one()
    assert proposal.order_date is None
    assert proposal.insert_date is not None
    db.execute(text("SET SESSION sql_mode=DEFAULT"))

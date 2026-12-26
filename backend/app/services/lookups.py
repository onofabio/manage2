"""Tables of the choices offered by the forms (FR-46, FR-98), for administrators only."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories import lookups as repo
from app.repositories.lookups import LOOKUPS, Lookup, LookupRow
from app.schemas.settings import LookupItem, LookupItemWrite, LookupTable
from app.services.settings import add_history, error, plain_text


def _is_free(table: LookupTable, usage: int) -> bool:
    """A value in use cannot be deleted. The products can: proposals keep their own copy."""
    return usage == 0 or table is LookupTable.products


def _to_item(table: LookupTable, row: LookupRow, usage: int) -> LookupItem:
    return LookupItem.model_construct(
        id=row.id,
        name=getattr(row, LOOKUPS[table].name.key) or "",
        description=getattr(row, "description", ""),
        usage=usage,
        can_delete=_is_free(table, usage),
    )


def list_items(db: Session, table: LookupTable) -> list[LookupItem]:
    return [_to_item(table, row, usage) for row, usage in repo.rows(db, LOOKUPS[table])]


def _load(db: Session, lookup: Lookup, item_id: int) -> LookupRow:
    row = repo.get(db, lookup, item_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="item_not_found")
    return row


def _checked_name(db: Session, lookup: Lookup, value: str, exclude_id: int | None) -> str:
    name = plain_text(value, "name")
    if not name:
        raise error("name_required", "name")
    if len(name) > lookup.max_length:
        raise error("too_long", "name")
    if repo.name_exists(db, lookup, name, exclude_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"code": "name_exists", "field": "name"}
        )
    return name


def create_item(db: Session, user: User, table: LookupTable, data: LookupItemWrite) -> LookupItem:
    lookup = LOOKUPS[table]
    name = _checked_name(db, lookup, data.name, None)
    row: LookupRow = lookup.model(**{lookup.name.key: name})
    if table is LookupTable.products:
        row.description = plain_text(data.description, "description")  # type: ignore[union-attr]
    db.add(row)
    db.flush()
    add_history(db, user, row.id, f"Added {lookup.label}: {name}")
    db.commit()
    return _to_item(table, row, repo.usage(db, lookup, row))


def update_item(
    db: Session, user: User, table: LookupTable, item_id: int, data: LookupItemWrite
) -> LookupItem:
    lookup = LOOKUPS[table]
    row = _load(db, lookup, item_id)
    old = getattr(row, lookup.name.key) or ""
    message = f"Updated {lookup.label}: {old}"
    if data.name.strip() != old.strip():  # an odd name already in the table may stay
        name = _checked_name(db, lookup, data.name, row.id)
        setattr(row, lookup.name.key, name)
        message += f" -> {name}"
        if table is LookupTable.legal_statuses and old:
            repo.rename_legal_status(db, old, name)
    if table is LookupTable.products:
        description = data.description.strip()
        if description != row.description.strip():  # type: ignore[union-attr]
            row.description = plain_text(description, "description")  # type: ignore[union-attr]
    db.flush()
    add_history(db, user, row.id, message)
    db.commit()
    return _to_item(table, row, repo.usage(db, lookup, row))


def delete_item(db: Session, user: User, table: LookupTable, item_id: int) -> None:
    lookup = LOOKUPS[table]
    row = _load(db, lookup, item_id)
    if not _is_free(table, repo.usage(db, lookup, row)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"code": "in_use", "field": ""}
        )
    add_history(db, user, row.id, f"Deleted {lookup.label}: {getattr(row, lookup.name.key)}")
    db.delete(row)
    db.commit()

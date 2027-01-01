"""Files of the attachments (FR-80), in `<storage_dir>/attachments` under generated names."""

import logging
from collections.abc import Iterable
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories import attachments as repo

log = logging.getLogger("app.attachments")


def folder() -> Path:
    return get_settings().storage_dir / "attachments"


def file_of(stored: str) -> Path | None:
    """The file of a row, or None when it is not there. Only the last part of the stored value
    counts: rows written by the legacy app cannot point outside the folder."""
    name = Path(stored).name
    if name in ("", ".", ".."):
        return None
    path = folder() / name
    return path if path.is_file() else None


def remove_unused(db: Session, stored: Iterable[str]) -> None:
    """Called after the rows are deleted and committed. A file that another row still uses
    stays; a failure leaves an orphan file and is only logged (no names: they are personal)."""
    for value in stored:
        path = file_of(value)
        if path is None or repo.is_used(db, value):
            continue
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            log.error("attachment file not removed error=%s", type(exc).__name__)

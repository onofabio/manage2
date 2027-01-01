"""Company page, "Allegati" tab: list, upload, download and delete (FR-80)."""

import secrets
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO
from urllib.parse import quote

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.visibility import can_delete_company_records
from app.models.activity import Attachment
from app.models.base import ENTITY_CUSTOMER
from app.models.history import History
from app.models.user import User
from app.repositories import attachments as repo
from app.repositories import company_detail as company_repo
from app.schemas.attachment import AttachmentItem
from app.services import attachment_files as files
from app.services.company_detail import load_editable, load_visible

# Legacy history messages (crm-php classes/Attachment.php), read by the daily report. Both store
# the id of the COMPANY, so the report can name it.
HISTORY_ADDED = "Added attachment"
HISTORY_DELETED = "Deleted attachment"

MAX_BYTES = 20 * 1024 * 1024
NAME_MAX = 100  # attachments.fileName
FALLBACK_NAME = "allegato"
EXTENSIONS = frozenset(
    {
        *("pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "odt", "ods", "odp"),
        *("txt", "csv", "rtf", "xml", "jpg", "jpeg", "png", "gif", "webp", "heic"),
        *("eml", "msg", "zip", "p7m"),
    }
)
_FORBIDDEN_IN_NAME = frozenset('\\/:*?"<>|')
_CHUNK = 1024 * 1024


@dataclass(frozen=True)
class Download:
    path: Path
    name: str

    @property
    def content_disposition(self) -> str:
        plain = unicodedata.normalize("NFKD", self.name).encode("ascii", "ignore").decode()
        plain = plain.strip(". ") or FALLBACK_NAME
        return f"attachment; filename=\"{plain}\"; filename*=UTF-8''{quote(self.name, safe='')}"


def clean_name(received: str) -> str:
    """The name to show and to propose on download: no folders, no control characters, at most
    NAME_MAX characters keeping the extension."""
    name = received.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(
        c for c in name if c not in _FORBIDDEN_IN_NAME and unicodedata.category(c)[0] != "C"
    ).strip()
    if name in ("", ".", ".."):
        return FALLBACK_NAME
    if len(name) > NAME_MAX:
        suffix = Path(name).suffix[:NAME_MAX]
        name = name[: NAME_MAX - len(suffix)] + suffix
    return name


def _error(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": code})


def _not_found(code: str = "attachment_not_found") -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=code)


def _item(row: Attachment) -> AttachmentItem:
    path = files.file_of(row.path)
    return AttachmentItem(
        id=row.id,
        name=clean_name(row.file_name or row.path),
        size=path.stat().st_size if path else None,
        available=path is not None,
        uploaded_by=row.user,
        insert_datetime=row.insert_datetime,
    )


def _history(db: Session, company_id: int, user: User, message: str) -> None:
    company_repo.add_history(
        db,
        History(
            history_datetime=now_local(),
            id_entity=company_id,
            entity_type=ENTITY_CUSTOMER,
            user=user.username,
            message=message,
        ),
    )


def _load(db: Session, company_id: int, attachment_id: int) -> Attachment:
    row = repo.get_for_company(db, company_id, attachment_id)
    if row is None:
        raise _not_found()
    return row


def list_attachments(db: Session, user: User, company_id: int) -> list[AttachmentItem]:
    company = load_visible(db, user, company_id)
    return [_item(row) for row in repo.list_for_company(db, company.id)]


def _store(source: BinaryIO, suffix: str) -> Path:
    """Copy to a temporary file first, so that a failed upload leaves nothing behind."""
    folder = files.folder()
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder, suffix=".part", delete=False) as target:
        partial = Path(target.name)
        try:
            size = 0
            while chunk := source.read(_CHUNK):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise _error("file_too_big")
                target.write(chunk)
            if size == 0:
                raise _error("empty_file")
        except BaseException:
            partial.unlink(missing_ok=True)
            raise
    return partial.rename(folder / f"{secrets.token_hex(16)}.{suffix}")


def add_attachment(
    db: Session, user: User, company_id: int, received_name: str, source: BinaryIO
) -> AttachmentItem:
    """The type is decided by the extension; the content is not inspected."""
    company = load_editable(db, user, company_id)
    name = clean_name(received_name)
    suffix = Path(name).suffix.lower().removeprefix(".")
    if suffix not in EXTENSIONS:
        raise _error("type_not_allowed")
    path = _store(source, suffix)
    try:
        now = now_local()
        row = Attachment(
            user=user.username,
            id_entity=company.id,
            entity_type=ENTITY_CUSTOMER,
            file_name=name,
            path=path.name,
            insert_datetime=now,
            last_update_datetime=now,
        )
        db.add(row)
        _history(db, company.id, user, HISTORY_ADDED)
        db.commit()
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return _item(row)


def download(db: Session, user: User, company_id: int, attachment_id: int) -> Download:
    company = load_visible(db, user, company_id)
    row = _load(db, company.id, attachment_id)
    path = files.file_of(row.path)
    if path is None:
        raise _not_found("file_not_available")
    return Download(path=path, name=clean_name(row.file_name or row.path))


def delete_attachment(db: Session, user: User, company_id: int, attachment_id: int) -> None:
    """Row first, then the file: better an orphan file than a row without its file."""
    company = load_visible(db, user, company_id)
    if not can_delete_company_records(user, company):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    row = _load(db, company.id, attachment_id)
    stored = row.path
    db.delete(row)
    _history(db, company.id, user, HISTORY_DELETED)
    db.commit()
    files.remove_unused(db, [stored])

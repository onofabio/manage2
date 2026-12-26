"""Settings page (FR-90 ... FR-96), for administrators only.

The legacy application reads and writes the same rows of `settings`: names, categories and format
of the values are its own. Only the values that change are written, so saving a section never
rewrites a text that nobody touched. The history says which section changed, never the values.
"""

import re
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from PIL import Image
from pydantic.networks import validate_email
from sqlalchemy.orm import Session

from app.core.clock import now_local
from app.core.html_text import clean_html, lines_to_html
from app.models.base import ENTITY_SETTINGS
from app.models.csv_list import join_csv, split_csv
from app.models.history import History
from app.models.user import User
from app.repositories import settings as repo
from app.schemas.settings import (
    GeneralSettings,
    LayoutColours,
    LayoutRead,
    LayoutWrite,
    MailServerRead,
    MailServerWrite,
    MenuLabels,
    MessageSettings,
    PecServerRead,
    PecServerWrite,
    ProposalSettings,
    SettingsRead,
)
from app.services.proposal_pdf import (
    HEX_COLOUR,
    LAYOUT_CATEGORY,
    LAYOUT_COLOURS,
    LOGO_SETTING,
    footer_lines,
    layout_colours,
    logo_dir,
    logo_path,
)

GENERAL = "GENERAL"
MENU = "SIDEBAR_LABELS"
MAIL = "MAIL"
PEC = "PEC"
PROPOSAL = "PROPOSAL"
INVOICE = "INVOICE"
REPORT_RECIPIENTS = "DAILY_REPORT_RECIPIENTS"

LOGO_MAX_BYTES = 500 * 1024
LOGO_MAX_SIDE = 4000
_LOGO_SUFFIXES = {"PNG": "png", "JPEG": "jpg"}
_OWN_LOGO = re.compile(r"logo-[0-9a-f]{16}\.(?:png|jpg)")

_HOST = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?")
# The legacy pages print these values without escaping them.
_UNSAFE = re.compile(r'[<>"\\\x00-\x1f\x7f]')
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_TEXT_MAX_BYTES = 65535


def error(code: str, field: str = "") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": code, "field": field}
    )


def _latin1(value: str, field: str) -> str:
    try:
        value.encode("cp1252")  # what MySQL calls latin1
    except UnicodeEncodeError as exc:
        raise error("invalid_characters", field) from exc
    return value


def plain_text(value: str, field: str) -> str:
    """One line of text that the legacy pages can show too."""
    value = value.strip()
    if _UNSAFE.search(value):
        raise error("invalid_characters", field)
    return _latin1(value, field)


def _email(value: str, field: str) -> str:
    value = value.strip()
    if value:
        try:
            validate_email(value)
        except ValueError as exc:
            raise error("invalid_email", field) from exc
        if not value.isascii() or "," in value:
            raise error("invalid_email", field)
    return value


def _host(value: str, field: str) -> str:
    value = value.strip()
    if value and not _HOST.fullmatch(value):
        raise error("invalid_host", field)
    return value


def _password(value: str, field: str) -> str:
    if _CONTROL.search(value):
        raise error("invalid_characters", field)
    return _latin1(value, field)


def _html(value: str, field: str) -> str:
    value = clean_html(value)
    if len(value) > _TEXT_MAX_BYTES:  # TEXT column; the value is ASCII
        raise error("too_long", field)
    return value


class _Changes:
    """Values of one category that differ from the stored ones."""

    def __init__(self, stored: dict[str, str]) -> None:
        self.stored = stored
        self.values: dict[str, str] = {}

    def differs(self, name: str, value: str) -> bool:
        return value.strip() != self.stored.get(name, "").strip()

    def put(self, name: str, value: str) -> None:
        self.values[name] = value


def _save(db: Session, user: User, category: str, changes: _Changes, section: str) -> None:
    if changes.values:
        repo.save(db, category, changes.values)
        add_history(db, user, 0, f"Updated settings: {section}")


def add_history(db: Session, user: User, entity_id: int, message: str) -> None:
    db.add(
        History(
            history_datetime=now_local(),
            id_entity=entity_id,
            entity_type=ENTITY_SETTINGS,
            user=user.username,
            message=message,
        )
    )


def _port(value: str | None) -> int | None:
    text = (value or "").strip()
    return int(text) if text.isascii() and text.isdigit() and 0 < int(text) <= 65535 else None


# General


def menu_labels(db: Session) -> MenuLabels:
    """FR-96. A longer label written in the legacy app is cut."""
    stored = repo.category(db, MENU)
    return MenuLabels(
        **{
            field: stored.get(f"{MENU}_{field.upper()}", "").strip()[:30]
            for field in MenuLabels.model_fields
        }
    )


def _general(db: Session) -> GeneralSettings:
    return GeneralSettings(
        only_admin_can_delete=repo.only_admin_can_delete(db),
        menu_labels=menu_labels(db),
        report_recipients=split_csv(repo.category(db, GENERAL).get(REPORT_RECIPIENTS)),
    )


def save_general(db: Session, user: User, data: GeneralSettings) -> GeneralSettings:
    current = _general(db)
    general = _Changes({})
    if data.only_admin_can_delete != current.only_admin_can_delete:
        general.put(repo.ONLY_ADMIN_CAN_DELETE, "1" if data.only_admin_can_delete else "0")
    recipients = [_email(value, "report_recipients") for value in data.report_recipients]
    recipients = list(dict.fromkeys(value for value in recipients if value))
    if recipients != current.report_recipients:
        general.put(REPORT_RECIPIENTS, join_csv(recipients))
    labels = _Changes({})
    for field, value in data.menu_labels.model_dump().items():
        if value.strip() != getattr(current.menu_labels, field):
            labels.put(f"{MENU}_{field.upper()}", plain_text(value, field))
    _save(db, user, GENERAL, general, "general")
    _save(db, user, MENU, labels, "menu")
    db.commit()
    return _general(db)


# Email servers


def _mail(db: Session) -> MailServerRead:
    stored = repo.category(db, MAIL)
    return MailServerRead(
        host=stored.get("SMTP_ADDRESS", ""),
        port=_port(stored.get("SMTP_PORT")),
        username=stored.get("SMTP_USERNAME", ""),
        ssl=stored.get("SMTP_SSL") == "SSL",
        has_password=bool(stored.get("SMTP_PASSWORD")),
    )


def _pec(db: Session) -> PecServerRead:
    stored = repo.category(db, PEC)
    return PecServerRead(
        host=stored.get("PEC_SMTP_ADDRESS", ""),
        port=_port(stored.get("PEC_SMTP_PORT")),
        username=stored.get("PEC_USERNAME", ""),
        from_email=stored.get("PEC_FROM_MAIL", ""),
        has_password=bool(stored.get("PEC_PASSWORD")),
    )


def _server_changes(
    stored: dict[str, str], data: MailServerWrite | PecServerWrite, address: str, account: str
) -> _Changes:
    """`address` and `account` are the prefixes of the setting names."""
    changes = _Changes(stored)
    port = "" if data.port is None else str(data.port)
    if changes.differs(f"{address}_ADDRESS", data.host):
        changes.put(f"{address}_ADDRESS", _host(data.host, "host"))
    if changes.differs(f"{address}_PORT", port):
        changes.put(f"{address}_PORT", port)
    if changes.differs(f"{account}_USERNAME", data.username):
        changes.put(f"{account}_USERNAME", plain_text(data.username, "username"))
    name = f"{account}_PASSWORD"
    if data.password is not None and data.password != stored.get(name, ""):
        changes.put(name, _password(data.password, "password"))
    return changes


def save_mail(db: Session, user: User, data: MailServerWrite) -> MailServerRead:
    changes = _server_changes(repo.category(db, MAIL), data, "SMTP", "SMTP")
    ssl = "SSL" if data.ssl else ""
    if changes.differs("SMTP_SSL", ssl):
        changes.put("SMTP_SSL", ssl)
    _save(db, user, MAIL, changes, "email")
    db.commit()
    return _mail(db)


def save_pec(db: Session, user: User, data: PecServerWrite) -> PecServerRead:
    changes = _server_changes(repo.category(db, PEC), data, "PEC_SMTP", "PEC")
    if changes.differs("PEC_FROM_MAIL", data.from_email):
        changes.put("PEC_FROM_MAIL", _email(data.from_email, "from_email"))
    _save(db, user, PEC, changes, "PEC")
    db.commit()
    return _pec(db)


# Emails of proposals and invoices

_MESSAGE_FIELDS = {
    "from_name": ("FROM_NAME", plain_text),
    "from_email": ("FROM_MAIL", _email),
    "subject_it": ("SUBJECT_ITA", plain_text),
    "body_it": ("BODY_ITA", _html),
    "subject_en": ("SUBJECT_ENG", plain_text),
    "body_en": ("BODY_ENG", _html),
}


def _message_values(stored: dict[str, str], prefix: str) -> dict[str, Any]:
    return {
        field: stored.get(f"{prefix}_{suffix}", "")
        for field, (suffix, _clean) in _MESSAGE_FIELDS.items()
    }


def _message_changes(stored: dict[str, str], prefix: str, data: MessageSettings) -> _Changes:
    changes = _Changes(stored)
    for field, (suffix, clean) in _MESSAGE_FIELDS.items():
        name, value = f"{prefix}_{suffix}", getattr(data, field)
        if changes.differs(name, value):
            changes.put(name, clean(value, field))
    return changes


def _proposals(db: Session) -> ProposalSettings:
    stored = repo.category(db, PROPOSAL)
    from_file = stored.get("PROPOSAL_MODE") == "FROM_FILE"
    return ProposalSettings.model_construct(
        mode="FROM_FILE" if from_file else "GENERATED", **_message_values(stored, PROPOSAL)
    )


def _invoices(db: Session) -> MessageSettings:
    # model_construct: a text longer than the limits, written by the legacy app, is still shown.
    return MessageSettings.model_construct(**_message_values(repo.category(db, INVOICE), INVOICE))


def save_proposals(db: Session, user: User, data: ProposalSettings) -> ProposalSettings:
    changes = _message_changes(repo.category(db, PROPOSAL), PROPOSAL, data)
    if data.mode != _proposals(db).mode:
        changes.put("PROPOSAL_MODE", data.mode)
    _save(db, user, PROPOSAL, changes, "proposals")
    db.commit()
    return _proposals(db)


def save_invoices(db: Session, user: User, data: MessageSettings) -> MessageSettings:
    changes = _message_changes(repo.category(db, INVOICE), INVOICE, data)
    _save(db, user, INVOICE, changes, "invoices")
    db.commit()
    return _invoices(db)


# Layout of the PDF


def _full_hex(colour: str) -> str:
    """#abc -> #aabbcc, the only format of the colour fields of the browsers."""
    colour = colour.lower()
    return "#" + "".join(c * 2 for c in colour[1:]) if len(colour) == 4 else colour


def _colours(stored: dict[str, str]) -> LayoutColours:
    return LayoutColours(**{k: _full_hex(v) for k, v in layout_colours(stored).items()})


def _layout(db: Session) -> LayoutRead:
    stored = repo.category(db, LAYOUT_CATEGORY)
    return LayoutRead.model_construct(
        colours=_colours(stored),
        default_colours=_colours({}),
        footer_text="\n".join(footer_lines(stored.get("FOOTER_TEXT", ""))),
        has_logo=logo_path(stored) is not None,
        own_logo=bool(stored.get(LOGO_SETTING)),
    )


def save_layout(db: Session, user: User, data: LayoutWrite) -> LayoutRead:
    current = _layout(db)
    changes = _Changes({})
    for field, value in data.colours.model_dump().items():
        if not HEX_COLOUR.fullmatch(value):
            raise error("invalid_colour", field)
        if _full_hex(value) != getattr(current.colours, field):
            changes.put(LAYOUT_COLOURS[field][0], _full_hex(value))
    lines = [" ".join(line.split()) for line in data.footer_text.splitlines()]
    footer = "\n".join(line for line in lines if line)
    if footer != current.footer_text:
        changes.put("FOOTER_TEXT", lines_to_html(footer))
    _save(db, user, LAYOUT_CATEGORY, changes, "PDF layout")
    db.commit()
    return _layout(db)


def current_logo(db: Session) -> Path:
    path = logo_path(repo.category(db, LAYOUT_CATEGORY))
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="logo_not_found")
    return path


def _remove_file(name: str) -> None:
    """Only files written by `save_logo`: the legacy logo stays."""
    if _OWN_LOGO.fullmatch(name):
        (logo_dir() / name).unlink(missing_ok=True)


def save_logo(db: Session, user: User, content: bytes) -> LayoutRead:
    """The file is accepted for what it holds: name and type sent by the browser are ignored."""
    if len(content) > LOGO_MAX_BYTES:
        raise error("logo_too_big", "logo")
    try:
        with Image.open(BytesIO(content), formats=list(_LOGO_SUFFIXES)) as image:
            suffix = _LOGO_SUFFIXES[image.format or ""]
            if max(image.size) > LOGO_MAX_SIDE:
                raise error("logo_too_big", "logo")
            image.load()
    except (OSError, SyntaxError, ValueError, KeyError, Image.DecompressionBombError) as exc:
        raise error("invalid_logo", "logo") from exc
    previous = repo.category(db, LAYOUT_CATEGORY).get(LOGO_SETTING, "")
    name = f"logo-{sha256(content).hexdigest()[:16]}.{suffix}"
    logo_dir().mkdir(parents=True, exist_ok=True)
    (logo_dir() / name).write_bytes(content)
    if name != previous:
        repo.save(db, LAYOUT_CATEGORY, {LOGO_SETTING: name})
        add_history(db, user, 0, "Updated settings: PDF logo")
        db.commit()
        _remove_file(previous)
    return _layout(db)


def delete_logo(db: Session, user: User) -> LayoutRead:
    """Back to the logo of the legacy app, if its file is in the storage folder."""
    previous = repo.category(db, LAYOUT_CATEGORY).get(LOGO_SETTING, "")
    if previous:
        repo.delete(db, LOGO_SETTING)
        add_history(db, user, 0, "Deleted PDF logo")
        db.commit()
        _remove_file(previous)
    return _layout(db)


def read_all(db: Session) -> SettingsRead:
    return SettingsRead.model_construct(
        general=_general(db),
        mail=_mail(db),
        pec=_pec(db),
        proposals=_proposals(db),
        invoices=_invoices(db),
        layout=_layout(db),
    )

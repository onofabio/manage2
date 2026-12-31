"""vCard 3.0 of a contact (FR-32): text and file name, built in memory."""

import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import quote

from app.models.contact import Contact
from app.models.customer import Customer
from app.services.rfc_text import clean, document, escape

FALLBACK_NAME = "Contatto"
_UNSAFE_IN_FILE_NAME = re.compile(r'[/\\:*?"<>|\x00-\x1f\x7f]')


@dataclass(frozen=True)
class VCard:
    content: bytes
    filename: str
    ascii_filename: str

    @property
    def content_disposition(self) -> str:
        encoded = quote(self.filename, safe="")
        return f"attachment; filename=\"{self.ascii_filename}\"; filename*=UTF-8''{encoded}"


def _value(value: str | None) -> str:
    """Empty for blank values and for "-", which the legacy app uses for "nothing"."""
    text = clean(value)
    return "" if text == "-" else text


def _file_name(contact: Contact) -> tuple[str, str]:
    fallback = f"contatto-{contact.id}"
    name = " ".join(p for p in (_value(contact.first_name), _value(contact.last_name)) if p)
    name = " ".join(_UNSAFE_IN_FILE_NAME.sub("", name).split()).strip(". ") or fallback
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().strip(". ")
    return f"{name}.vcf", f"{plain or fallback}.vcf"


def contact_vcard(contact: Contact, company: Customer | None) -> VCard:
    title = _value(contact.title)
    first = _value(contact.first_name)
    last = _value(contact.last_name)
    organisation = _value(company.company) if company else ""
    email = _value(contact.email)
    full_name = " ".join(p for p in (title, first, last) if p)

    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        "N:" + ";".join(escape(part) for part in (last, first, "", title, "")),
        "FN:" + escape(full_name or organisation or email or FALLBACK_NAME),
    ]
    for prop, value in (
        ("ORG", organisation),
        ("TITLE", _value(contact.role)),
        ("EMAIL;TYPE=INTERNET,PREF", email),
        ("EMAIL;TYPE=INTERNET", _value(contact.email2)),
        ("TEL;TYPE=VOICE,PREF", _value(contact.phone)),
        ("TEL;TYPE=CELL,VOICE", _value(contact.mobile)),
        ("TEL;TYPE=WORK,VOICE", _value(contact.office_phone)),
        ("TEL;TYPE=WORK,VOICE", _value(contact.office_phone2)),
    ):
        if value:
            lines.append(f"{prop}:{escape(value)}")
    # A URI is not escaped like a text, but must stay on its line.
    if website := " ".join(_value(contact.website).split()):
        lines.append(f"URL:{website}")
    if note := _value(contact.note):
        lines.append(f"NOTE:{escape(note)}")
    lines.append("END:VCARD")

    content = document(lines)
    filename, ascii_filename = _file_name(contact)
    return VCard(content=content, filename=filename, ascii_filename=ascii_filename)

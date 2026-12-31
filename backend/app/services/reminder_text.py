"""Stored text of a reminder (FR-61) and Italian labels of the legacy reminder types."""

import re

TYPE_LABELS = {
    "Call": "Telefonata",
    "Meeting": "Incontro",
    "Email": "Email",
    "Offer": "Offerta",
    "Other": "Altro",
}
# FR-61: the legacy app appends the entity to the text it stores (and sends in the invite).
COMPANY_SUFFIX = " - Azienda: "
# Suffix written by the legacy app, in Italian or English, at the end of the stored text.
_SUFFIX_RE = re.compile(r" - (?:Azienda|Company): [^\r\n]*\Z")


def strip_suffix(text: str) -> str:
    """Text as the user wrote it, without the entity reference added on save (FR-61)."""
    return _SUFFIX_RE.sub("", text)

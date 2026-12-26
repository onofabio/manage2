"""HTML of the email texts (FR-92, FR-93), written in the settings page.

The input is never copied: a new document is written with a few known tags and escaped text, so
nothing else can reach the emails or the pages of the two applications that show these texts.
"""

import re
from html import escape
from html.parser import HTMLParser

_TAGS = {"p", "strong", "em", "u", "a", "ul", "ol", "li"}
_ALIASES = {"b": "strong", "i": "em", "div": "p"}
_BLOCKS = {"p", "ul", "ol", "li"}
_SKIPPED = {"script", "style", "head", "title", "template"}
_LINK = re.compile(r"(?:https?://|mailto:)[^\s]+", re.IGNORECASE)


def to_ascii(text: str) -> str:
    """The tables are latin1: the other characters are written as HTML entities."""
    return text.encode("ascii", "xmlcharrefreplace").decode("ascii")


class _Writer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.open: list[str] = []
        self.skipping = 0

    def close_tag(self, tag: str) -> None:
        while self.open:
            last = self.open.pop()
            self.parts.append(f"</{last}>" + ("\n" if last in _BLOCKS else ""))
            if last == tag:
                break

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIPPED:
            self.skipping += 1
            return
        if self.skipping:
            return
        if tag == "br":
            self.parts.append("<br />")
            return
        tag = _ALIASES.get(tag, tag)
        if tag not in _TAGS:
            return
        if tag in {"p", "ul", "ol"} and "p" in self.open:
            self.close_tag("p")  # a paragraph holds no other block
        if tag == "a":
            href = (dict(attrs).get("href") or "").strip()
            if not _LINK.fullmatch(href):
                return
            self.parts.append(f'<a href="{escape(href)}">')
        else:
            self.parts.append(f"<{tag}>")
        self.open.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED:
            self.skipping = max(0, self.skipping - 1)
            return
        tag = _ALIASES.get(tag, tag)
        if not self.skipping and tag in self.open:
            self.close_tag(tag)

    def handle_data(self, data: str) -> None:
        if not self.skipping:
            self.parts.append(escape(data, quote=False))


def clean_html(text: str) -> str:
    writer = _Writer()
    writer.feed(text)
    writer.close()
    if writer.open:
        writer.close_tag(writer.open[0])
    return to_ascii("".join(writer.parts)).strip()


def lines_to_html(text: str) -> str:
    """Plain lines as one HTML paragraph (footer of the PDF, FR-94)."""
    lines = [escape(line.strip(), quote=False) for line in text.strip().splitlines()]
    return to_ascii(f"<p>{'<br />'.join(lines)}</p>") if any(lines) else ""

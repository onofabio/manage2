"""SMTP connection and messages. Credentials come from the environment only."""

import smtplib
import ssl
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from email.headerregistry import Address
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from jinja2 import Environment, FileSystemLoader

from app.core.config import Settings

TIMEOUT_SECONDS = 30

_templates = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parent.parent / "templates"),
    autoescape=True,
)


class Sender(Protocol):
    def send_message(self, message: EmailMessage) -> object: ...


type Connect = Callable[[], AbstractContextManager[Sender]]


@contextmanager
def smtp_connection(settings: Settings) -> Iterator[Sender]:
    """Implicit TLS with SMTP_SSL, otherwise STARTTLS when the server offers it."""
    context = ssl.create_default_context()
    server: smtplib.SMTP
    if settings.smtp_ssl:
        server = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=TIMEOUT_SECONDS, context=context
        )
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=TIMEOUT_SECONDS)
    with server:
        if not settings.smtp_ssl:
            server.ehlo()
            if server.has_extn("starttls"):
                server.starttls(context=context)
                server.ehlo()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        yield server


def one_line(value: str) -> str:
    """Header values come from the database: no line breaks."""
    return " ".join(value.split())


def reminder_message(
    settings: Settings, *, to: str, entity: str, type_label: str, due: str, text: str
) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = one_line(f"Promemoria: {entity}")
    message["From"] = Address(
        display_name=one_line(settings.reminder_from_name),
        addr_spec=settings.reminder_from_email,
    )
    message["To"] = to
    message.set_content(f"{entity}\nTipo: {type_label}\nScadenza: {due}\n\n{text}\n")
    html = _templates.get_template("reminder.html").render(
        entity=entity, type_label=type_label, due=due, text=text
    )
    message.add_alternative(html, subtype="html")
    return message


def report_message(settings: Settings, to: str, subject: str, body: str) -> EmailMessage:
    """Plain text message with the sender of the reminder emails (FR-100)."""
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = Address(
        display_name=one_line(settings.reminder_from_name),
        addr_spec=settings.reminder_from_email,
    )
    message["To"] = to
    message.set_content(body + "\n")
    return message

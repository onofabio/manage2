"""AC-62/63 (invitation part) and AC-62b: calendar invitations and file of a reminder (FR-62)."""

from datetime import datetime, timedelta
from email.message import EmailMessage

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import get_mail_connect
from app.core.clock import now_local
from app.core.config import Settings, get_settings
from app.models.activity import Reminder, ReminderType
from app.models.customer import Customer
from tests.conftest import FakeMailServer
from tests.factories import PASSWORD, make_customer, make_user
from tests.jobs.helpers import settings

BOTH = ["anna@example.com", "luca@example.com"]
DUE = (now_local() + timedelta(days=30)).replace(hour=10, minute=0, second=0)


@pytest.fixture
def config() -> Settings:
    return settings(invites_enabled=True)


@pytest.fixture
def company(db: Session) -> Customer:
    db.add(ReminderType(id=1, text="Call"))
    db.add(ReminderType(id=2, text="Meeting"))
    for name in ("anna", "luca", "marco"):
        make_user(db, name, admin=name == "anna")
    db.flush()
    return make_customer(db, "Acme")


@pytest.fixture
def api(
    client: TestClient, mail_server: FakeMailServer, config: Settings, company: Customer
) -> TestClient:
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_settings] = lambda: config
    overrides[get_mail_connect] = lambda: mail_server.connect
    login = client.post("/api/v1/auth/login", json={"username": "anna", "password": PASSWORD})
    assert login.status_code == 200
    return client


def body(**values: object) -> dict[str, object]:
    data: dict[str, object] = {
        "reminder_type": 2,
        "text": "Presentare l'offerta",
        "due_datetime": DUE.isoformat(timespec="minutes"),
        "alert": 30,
        "users": ["anna", "luca"],
    }
    data.update(values)
    return data


def url(company: Customer, reminder_id: int | None = None) -> str:
    base = f"/api/v1/companies/{company.id}/reminders"
    return base if reminder_id is None else f"{base}/{reminder_id}"


def create(api: TestClient, company: Customer, **values: object) -> int:
    response = api.post(url(company), json=body(**values))
    assert response.status_code == 201
    return int(response.json()["id"])


def calendar(message: EmailMessage) -> str:
    part = next(p for p in message.walk() if p.get_content_type() == "text/calendar")
    return str(part.get_content()).replace("\r\n ", "").replace("\n ", "")


def sent(server: FakeMailServer) -> list[tuple[str, str]]:
    """(subject prefix, recipient) of what left since the last call."""
    result = sorted((str(m["Subject"]).split(":")[0], str(m["To"])) for m in server.sent)
    server.sent.clear()
    return result


def test_fr62_each_assignee_gets_a_30_minute_invite_with_the_notice(
    api: TestClient, company: Customer, mail_server: FakeMailServer
) -> None:
    reminder_id = create(api, company)

    assert mail_server.recipients == BOTH
    message = mail_server.sent[0]
    assert str(message["Subject"]).startswith("Invito: Incontro \u2013 Acme \u2013 ")
    text = calendar(message)
    assert "METHOD:REQUEST" in text
    assert f"UID:reminder-{reminder_id}@manage2" in text
    assert f"DTSTART;TZID=Europe/Rome:{DUE:%Y%m%d}T100000" in text
    assert f"DTEND;TZID=Europe/Rome:{DUE:%Y%m%d}T103000" in text
    assert "TRIGGER:-PT30M" in text
    assert "DESCRIPTION:Presentare l'offerta" in text
    assert f"mailto:{message['To']}" in text
    assert [p.get_filename() for p in message.iter_attachments()].count("invito.ics") == 1


def test_fr62_no_notice_no_alarm(
    api: TestClient, company: Customer, mail_server: FakeMailServer
) -> None:
    create(api, company, alert=-1)

    assert "VALARM" not in calendar(mail_server.sent[0])


def test_fr62_update_only_when_the_event_changes(
    api: TestClient, company: Customer, mail_server: FakeMailServer
) -> None:
    reminder_id = create(api, company)
    mail_server.sent.clear()

    assert api.put(url(company, reminder_id), json=body()).status_code == 200
    assert api.put(f"{url(company, reminder_id)}/state", json={"closed": True}).status_code == 200
    assert api.put(url(company, reminder_id), json=body(alert=60)).status_code == 200
    assert api.put(f"{url(company, reminder_id)}/state", json={"closed": False}).status_code == 200
    assert mail_server.sent == []

    api.put(url(company, reminder_id), json=body(alert=60, text="Nuovo testo"))
    assert f"UID:reminder-{reminder_id}@manage2" in calendar(mail_server.sent[0])
    assert sent(mail_server) == [("Aggiornato", a) for a in BOTH]


def test_fr62_added_and_removed_assignees(
    api: TestClient, company: Customer, mail_server: FakeMailServer
) -> None:
    reminder_id = create(api, company)
    mail_server.sent.clear()

    api.put(url(company, reminder_id), json=body(users=["anna", "marco"]))

    assert sent(mail_server) == [
        ("Annullato", "luca@example.com"),
        ("Invito", "marco@example.com"),
    ]


def test_fr62_delete_cancels_the_event(
    api: TestClient, company: Customer, mail_server: FakeMailServer
) -> None:
    reminder_id = create(api, company)
    mail_server.sent.clear()

    assert api.delete(url(company, reminder_id)).status_code == 204

    text = calendar(mail_server.sent[0])
    assert "METHOD:CANCEL" in text and "STATUS:CANCELLED" in text
    assert f"UID:reminder-{reminder_id}@manage2" in text
    assert sent(mail_server) == [("Annullato", a) for a in BOTH]


def test_fr62_deleting_the_company_cancels_its_events(
    api: TestClient, company: Customer, mail_server: FakeMailServer
) -> None:
    create(api, company)
    mail_server.sent.clear()

    assert api.delete(f"/api/v1/companies/{company.id}").status_code == 204

    assert sent(mail_server) == [("Annullato", a) for a in BOTH]


def test_fr62_past_reminders_send_nothing(
    api: TestClient, company: Customer, mail_server: FakeMailServer
) -> None:
    past = datetime(2020, 1, 1, 9, 0).isoformat(timespec="minutes")
    reminder_id = create(api, company, due_datetime=past)
    api.delete(url(company, reminder_id))

    assert mail_server.sent == []


def test_fr62_disabled_sends_nothing(
    api: TestClient, company: Customer, mail_server: FakeMailServer, config: Settings
) -> None:
    config.invites_enabled = False

    create(api, company)

    assert mail_server.sent == []


def test_fr62_the_save_succeeds_with_the_mail_server_down(
    api: TestClient, db: Session, company: Customer, mail_server: FakeMailServer
) -> None:
    mail_server.unreachable = True

    reminder_id = create(api, company)

    assert db.get(Reminder, reminder_id) is not None


def test_fr62_download(api: TestClient, company: Customer, config: Settings) -> None:
    config.invites_enabled = False
    reminder_id = create(api, company, text="Riga 1\nBEGIN:VEVENT; a, b " + "è" * 80)

    response = api.get(f"{url(company, reminder_id)}/ics")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/calendar; charset=utf-8"
    assert f"promemoria-{reminder_id}.ics" in response.headers["content-disposition"]
    assert all(len(line) <= 75 for line in response.content.split(b"\r\n"))
    text = response.content.decode().replace("\r\n ", "")
    assert "METHOD:PUBLISH" in text and "ATTENDEE" not in text
    assert text.count("\r\nBEGIN:VEVENT") == 1
    assert "Riga 1\\nBEGIN:VEVENT\\; a\\, b " in text
    assert api.get(f"{url(company, reminder_id + 999)}/ics").status_code == 404


def test_fr62_download_needs_a_session(client: TestClient, company: Customer) -> None:
    assert client.get(f"{url(company, 1)}/ics").status_code == 401

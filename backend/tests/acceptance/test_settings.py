"""FR-90 ... FR-98 / AC-90, AC-98: settings page, on the rows shared with the legacy app."""

from io import BytesIO
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.html_text import clean_html
from app.core.permissions import Permission
from app.models.activity import NoteType, ReminderType
from app.models.history import History
from app.models.lookup import CustomerLegalStatus, Referrer, Setting
from app.models.proposal import ProposalItem, ProposalProduct
from app.models.user import User
from app.services.proposal_pdf import footer_lines
from tests.factories import (
    PASSWORD,
    make_customer,
    make_note,
    make_proposal,
    make_reminder,
    make_user,
)

URL = "/api/v1/settings"
LEGACY_BODY = '<p>Buongiorno,</p>\r\n\r\n<p style="color:red">Connettivit&agrave;&nbsp;</p>\r\n'


def _login(client: TestClient, username: str) -> dict[str, Any]:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200
    user: dict[str, Any] = response.json()
    return user


@pytest.fixture
def admin(client: TestClient, db: Session) -> User:
    user = make_user(db, "admin", admin=True)
    _login(client, "admin")
    return user


@pytest.fixture
def storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(get_settings(), "storage_dir", tmp_path)
    return tmp_path / "layout" / "logo"


def _set(db: Session, category: str, **values: str) -> None:
    db.add_all(Setting(name=n, value=v, category=category) for n, v in values.items())
    db.flush()


def _get(db: Session, name: str) -> str | None:
    return db.scalar(select(Setting.value).where(Setting.name == name))


def _messages(db: Session) -> list[str]:
    return list(db.scalars(select(History.message).order_by(History.id)).all())


def _code(response: Any) -> tuple[int, str, str]:
    detail = response.json()["detail"]
    return response.status_code, detail["code"], detail["field"]


def test_ac90_only_administrators(client: TestClient, db: Session) -> None:
    anna = make_user(db, "anna", perms=int(Permission.READ_ALL | Permission.EDIT_ALL))
    anna.superadmin = 1
    db.flush()
    calls = [
        ("GET", ""),
        ("PUT", "/general"),
        ("PUT", "/mail"),
        ("PUT", "/pec"),
        ("PUT", "/proposals"),
        ("PUT", "/invoices"),
        ("PUT", "/layout"),
        ("GET", "/layout/preview"),
        ("GET", "/layout/logo"),
        ("PUT", "/layout/logo"),
        ("DELETE", "/layout/logo"),
        ("GET", "/tables/products"),
        ("POST", "/tables/products"),
        ("PUT", "/tables/products/1"),
        ("DELETE", "/tables/products/1"),
    ]
    assert all(client.request(m, URL + path).status_code == 401 for m, path in calls)
    _login(client, "anna")
    assert all(client.request(m, URL + path).status_code == 403 for m, path in calls)


def test_ac90_mail_password_is_kept_and_never_returned(
    client: TestClient, db: Session, admin: User
) -> None:
    _set(db, "MAIL", SMTP_ADDRESS="localhost", SMTP_PORT="25", SMTP_SSL="", SMTP_PASSWORD="s3gr&to")
    _set(db, "PEC", PEC_PASSWORD="altr0", PEC_SMTP_PORT="")
    response = client.get(URL)
    assert "s3gr" not in response.text and "altr0" not in response.text
    mail = {"host": "localhost", "port": 25, "username": "", "ssl": False, "has_password": True}
    assert response.json()["mail"] == mail
    assert response.json()["pec"]["port"] is None

    body = {"host": " smtp.example.com ", "port": 465, "username": "crm", "ssl": True}
    response = client.put(f"{URL}/mail", json=body)
    assert response.json() == {**body, "host": "smtp.example.com", "has_password": True}
    assert _get(db, "SMTP_PASSWORD") == "s3gr&to"
    assert (_get(db, "SMTP_PORT"), _get(db, "SMTP_SSL")) == ("465", "SSL")
    client.put(f"{URL}/mail", json={**body, "password": 'nuo"va\\ '})
    assert _get(db, "SMTP_PASSWORD") == 'nuo"va\\ '
    assert client.put(f"{URL}/mail", json={**body, "password": ""}).json()["has_password"] is False
    assert _messages(db) == ["Updated settings: email"] * 3
    # Nothing changes: nothing is written.
    client.put(f"{URL}/mail", json=body)
    assert len(_messages(db)) == 3

    pec = {"host": "smtp.pec.it", "port": 465, "username": "x", "from_email": "x@pec.it"}
    assert client.put(f"{URL}/pec", json=pec).json() == {**pec, "has_password": True}
    row = db.scalar(select(Setting).where(Setting.name == "PEC_FROM_MAIL"))
    assert row is not None and (row.value, row.category) == ("x@pec.it", "PEC")


@pytest.mark.parametrize(
    ("section", "values", "code", "field"),
    [
        ("mail", {"host": "http://smtp"}, "invalid_host", "host"),
        ("mail", {"username": "a\nb"}, "invalid_characters", "username"),
        ("mail", {"password": "\u4e2d"}, "invalid_characters", "password"),
        ("pec", {"from_email": "pec"}, "invalid_email", "from_email"),
        ("invoices", {"subject_it": 'Fattura "A"'}, "invalid_characters", "subject_it"),
        ("invoices", {"subject_en": "Invoice\r\nBcc: x@y.it"}, "invalid_characters", "subject_en"),
        ("invoices", {"body_it": "\u4e2d" * 9000}, "too_long", "body_it"),
    ],
)
def test_fr90_invalid_values(
    client: TestClient, admin: User, section: str, values: Any, code: str, field: str
) -> None:
    assert _code(client.put(f"{URL}/{section}", json=values)) == (422, code, field)


def test_fr90_port_range(client: TestClient, admin: User) -> None:
    assert client.put(f"{URL}/mail", json={"port": 70000}).status_code == 422


def test_ac92_untouched_texts_are_not_rewritten(
    client: TestClient, db: Session, admin: User
) -> None:
    _set(
        db,
        "PROPOSAL",
        PROPOSAL_MODE="FROM_FILE",
        PROPOSAL_BODY_ITA=LEGACY_BODY,
        PROPOSAL_BODY_ENG=LEGACY_BODY,
        PROPOSAL_SUBJECT_ITA="Invio offerta ",
    )
    data = client.get(URL).json()["proposals"]
    assert data["mode"] == "FROM_FILE"
    assert data["body_it"] == LEGACY_BODY
    data["body_en"] = '<div>Costo: 5 € – <b>ok</b><script>alert(1)</script></div><img src="x">'
    data["from_name"] = "313 Group"
    saved = client.put(f"{URL}/proposals", json=data).json()
    assert _get(db, "PROPOSAL_BODY_ITA") == LEGACY_BODY
    assert _get(db, "PROPOSAL_SUBJECT_ITA") == "Invio offerta "
    assert _get(db, "PROPOSAL_BODY_ENG") == saved["body_en"]
    assert saved["body_en"] == "<p>Costo: 5 &#8364; &#8211; <strong>ok</strong></p>"
    assert _get(db, "PROPOSAL_FROM_NAME") == "313 Group"
    assert _messages(db) == ["Updated settings: proposals"]


def test_fr92_clean_html() -> None:
    assert clean_html('<a href="javascript:alert(1)" onclick="x">a</a>') == "a"
    assert clean_html('<a href="https://x.it/?a=1&amp;b=%22">a</a>') == (
        '<a href="https://x.it/?a=1&amp;b=%22">a</a>'
    )
    assert clean_html("<p>a<p>b<ul><li>c") == "<p>a</p>\n<p>b</p>\n<ul><li>c</li>\n</ul>"
    assert clean_html("&lt;script&gt; <svg onload=x>") == "&lt;script&gt;"


def test_ac96_menu_labels_for_everybody(client: TestClient, db: Session, admin: User) -> None:
    make_user(db, "anna")
    body = client.get(URL).json()["general"]
    assert body == {
        "only_admin_can_delete": True,
        "menu_labels": {"companies": "", "contacts": "", "proposals": ""},
        "report_recipients": [],
    }
    body["menu_labels"]["companies"] = " Clienti "
    body["report_recipients"] = ["a@example.com", " a@example.com", "b@example.com", ""]
    saved = client.put(f"{URL}/general", json=body).json()
    assert saved["menu_labels"]["companies"] == "Clienti"
    assert saved["report_recipients"] == ["a@example.com", "b@example.com"]
    assert _get(db, "SIDEBAR_LABELS_COMPANIES") == "Clienti"
    assert _messages(db) == ["Updated settings: general", "Updated settings: menu"]
    labels = {"companies": "Clienti", "contacts": "", "proposals": ""}
    assert _login(client, "anna")["menu_labels"] == labels
    assert client.get("/api/v1/auth/me").json()["menu_labels"] == labels
    _login(client, "admin")
    saved["menu_labels"]["contacts"] = "<b>"
    expected = (422, "invalid_characters", "contacts")
    assert _code(client.put(f"{URL}/general", json=saved)) == expected
    saved["report_recipients"] = ["a@example.com,b"]
    expected = (422, "invalid_email", "report_recipients")
    assert _code(client.put(f"{URL}/general", json=saved)) == expected


def test_ac_auth_03_who_can_delete_is_a_setting(
    client: TestClient, db: Session, admin: User
) -> None:
    make_user(db, "anna")
    acme = make_customer(db, "Acme", assigned_user="anna")
    general = client.get(URL).json()["general"]
    client.put(f"{URL}/general", json={**general, "only_admin_can_delete": False})
    url = f"/api/v1/companies/{acme.id}"
    _login(client, "anna")
    assert client.get(url).json()["can_delete"] is True
    _login(client, "admin")
    client.put(f"{URL}/general", json={**general, "only_admin_can_delete": True})
    _login(client, "anna")
    assert client.get(url).json()["can_delete"] is False
    assert client.delete(url).status_code == 403


def test_ac94_layout(client: TestClient, db: Session, admin: User, storage: Path) -> None:
    footer = '<p>313 Group srl<br />\r\nVia Moro&nbsp;- <a href="x">www</a></p>'
    _set(db, "LAYOUT", ITEMS_BGCOLOR="#ABC", FOOTER_TEXT=footer, PHPSESSID="x")
    layout = client.get(URL).json()["layout"]
    assert layout["colours"]["items_bg"] == "#aabbcc"
    assert layout["colours"]["header1_bg"] == layout["default_colours"]["header1_bg"] == "#1f52a0"
    assert layout["footer_text"] == "313 Group srl\nVia Moro - www"
    assert client.put(f"{URL}/layout", json=layout).status_code == 200
    assert _get(db, "FOOTER_TEXT") == footer and _get(db, "ITEMS_BGCOLOR") == "#ABC"
    assert _messages(db) == []

    layout["colours"]["footer_bg"] = "#112233"
    layout["footer_text"] = "Riga <1>\n\n  Riga però 2 "
    assert client.put(f"{URL}/layout", json=layout).json()["footer_text"] == "Riga <1>\nRiga però 2"
    assert _get(db, "FOOTER_BGCOLOR") == "#112233"
    assert _get(db, "HEADER1_BGCOLOR") is None
    assert footer_lines(_get(db, "FOOTER_TEXT") or "") == ["Riga <1>", "Riga però 2"]
    response = client.get(f"{URL}/layout/preview")
    assert response.headers["content-type"] == "application/pdf"
    text = PdfReader(BytesIO(response.content)).pages[0].extract_text()
    assert "Azienda di esempio" in text and "Riga però 2" in text
    layout["colours"]["footer_bg"] = "red"
    expected = (422, "invalid_colour", "footer_bg")
    assert _code(client.put(f"{URL}/layout", json=layout)) == expected


def _image(kind: str, size: tuple[int, int] = (40, 20)) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, "red").save(output, kind)
    return output.getvalue()


def test_ac94_logo(client: TestClient, db: Session, admin: User, storage: Path) -> None:
    storage.mkdir(parents=True)
    (storage / "logo.jpg").write_bytes(_image("JPEG"))
    _set(db, "LAYOUT", LOGO="logo.jpg")

    def upload(content: bytes, name: str = "../../x.php") -> Any:
        return client.put(f"{URL}/layout/logo", files={"file": (name, content, "image/png")})

    first = upload(_image("PNG")).json()
    assert first["has_logo"] and first["own_logo"]
    assert client.get(f"{URL}/layout/logo").headers["content-type"] == "image/png"
    # The storage folder is outside the working folder, as in production: the PDF has the logo.
    preview = PdfReader(BytesIO(client.get(f"{URL}/layout/preview").content))
    assert len(preview.pages[0].images) == 1
    upload(_image("PNG", (50, 20)))
    # The previous upload is gone, the legacy logo and its setting are untouched.
    names = sorted(path.name for path in storage.iterdir())
    assert len(names) == 2 and "logo.jpg" in names and _get(db, "LOGO_MANAGE2") in names
    assert _get(db, "LOGO") == "logo.jpg"

    assert _code(upload(b"<svg onload=x>", "a.png")) == (422, "invalid_logo", "logo")
    assert _code(upload(_image("GIF"), "a.png")) == (422, "invalid_logo", "logo")
    assert _code(upload(b"x" * 600_000)) == (422, "logo_too_big", "logo")
    assert _code(upload(_image("PNG", (4100, 10)))) == (422, "logo_too_big", "logo")

    after = client.delete(f"{URL}/layout/logo").json()
    assert after["has_logo"] and not after["own_logo"]
    assert [path.name for path in storage.iterdir()] == ["logo.jpg"]
    assert client.get(f"{URL}/layout/logo").headers["content-type"] == "image/jpeg"


def _items(client: TestClient, table: str) -> list[tuple[str, int, bool]]:
    items = client.get(f"{URL}/tables/{table}").json()
    return [(item["name"], item["usage"], item["can_delete"]) for item in items]


@pytest.fixture
def empty_tables(db: Session) -> None:
    for model in (CustomerLegalStatus, Referrer, NoteType, ReminderType, ProposalProduct):
        db.execute(delete(model))


@pytest.mark.usefixtures("empty_tables")
@pytest.mark.parametrize(
    "table", ["legal-statuses", "referrers", "note-types", "reminder-types", "products"]
)
def test_ac98_create_rename_and_delete(
    client: TestClient, db: Session, admin: User, table: str
) -> None:
    url = f"{URL}/tables/{table}"
    created = client.post(url, json={"name": " Fiera ", "description": "Stand"})
    assert created.status_code == 201
    item = created.json()
    assert item["name"] == "Fiera"
    assert item["description"] == ("Stand" if table == "products" else "")
    assert _code(client.post(url, json={"name": "FIERA"})) == (409, "name_exists", "name")
    assert _code(client.post(url, json={"name": " "})) == (422, "name_required", "name")
    assert _code(client.post(url, json={"name": "x" * 101})) == (422, "too_long", "name")
    assert _code(client.post(url, json={"name": 'a"b'})) == (422, "invalid_characters", "name")
    assert client.put(f"{url}/{item['id']}", json={"name": "FIERA"}).json()["name"] == "FIERA"
    assert client.put(f"{url}/0", json={"name": "x"}).status_code == 404
    assert client.delete(f"{url}/{item['id']}").status_code == 204
    assert _items(client, table) == []
    verbs = [message.split()[0] for message in _messages(db)]
    assert verbs == ["Added", "Updated", "Deleted"]


@pytest.mark.usefixtures("empty_tables")
def test_ac98_values_in_use(client: TestClient, db: Session, admin: User) -> None:
    db.add_all(
        [
            CustomerLegalStatus(id=1, name="SRL"),
            Referrer(id=1, value="Fiera"),
            NoteType(id=1, text="Call"),
            NoteType(id=2, text="Altro"),
            ReminderType(id=1, text="Call"),
            ProposalProduct(id=1, code="DOM", description="Domiciliazione"),
        ]
    )
    acme = make_customer(db, "Acme", legal_status="srl", referrer=1)
    other = make_customer(db, "Altra", legal_status="SPA")
    make_note(db, acme)
    make_reminder(db, acme)
    proposal = make_proposal(db, acme)
    db.add(ProposalItem(id_proposal=proposal.id, code="DOM", description="x", amount=1, discount=0))
    db.flush()
    assert _items(client, "note-types") == [("Call", 1, False), ("Altro", 0, True)]
    for table in ("legal-statuses", "referrers", "note-types", "reminder-types"):
        assert _items(client, table)[0][1:] == (1, False), table
        response = client.delete(f"{URL}/tables/{table}/1")
        assert _code(response) == (409, "in_use", "")

    # Companies keep the text of the legal status: they follow the new name.
    saved = client.put(f"{URL}/tables/legal-statuses/1", json={"name": "S.r.l."}).json()
    assert saved["usage"] == 1
    db.expire_all()
    assert (acme.legal_status, other.legal_status) == ("S.r.l.", "SPA")

    # Proposals keep their own copy of code and description.
    assert _items(client, "products") == [("DOM", 1, True)]
    assert client.delete(f"{URL}/tables/products/1").status_code == 204
    db.expire_all()
    assert db.scalar(select(ProposalItem.code)) == "DOM"

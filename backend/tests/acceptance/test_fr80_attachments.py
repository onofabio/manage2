"""AC-80, AC-80b, AC-80c: attachments of a company (FR-80)."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import Permission
from app.models.activity import Attachment
from app.models.customer import Customer
from app.models.history import History
from app.services import attachments
from tests.factories import PASSWORD, make_customer, make_user

PDF = b"%PDF-1.4 offer\x00\xff"


@pytest.fixture(autouse=True)
def storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(get_settings(), "storage_dir", tmp_path)
    monkeypatch.setattr(get_settings(), "only_admin_can_delete", True)
    return tmp_path / "attachments"


@pytest.fixture
def company(db: Session) -> Customer:
    make_user(db, "anna", admin=True)
    make_user(db, "luca")  # assigned to Acme: edits, does not delete
    return make_customer(db, "Acme", assigned_user="anna,luca")


def login(client: TestClient, username: str) -> TestClient:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200
    return client


def url(company: Customer, attachment_id: int | None = None) -> str:
    base = f"/api/v1/companies/{company.id}/attachments"
    return base if attachment_id is None else f"{base}/{attachment_id}"


def upload(api: TestClient, company: Customer, name: str = "offerta.pdf", data: bytes = PDF) -> Any:
    return api.post(url(company), files={"file": (name, data, "application/pdf")})


def stored(folder: Path) -> list[Path]:
    return sorted(folder.iterdir()) if folder.is_dir() else []


def row(db: Session, company: Customer, path: str, name: str = "vecchio.pdf") -> Attachment:
    now = company.insert_datetime
    item = Attachment(
        user="rimosso",
        id_entity=company.id,
        entity_type="CUSTOMER",
        file_name=name,
        path=path,
        insert_datetime=now,
        last_update_datetime=now,
    )
    db.add(item)
    db.flush()
    return item


def messages(db: Session, company: Customer) -> list[str]:
    query = select(History.message).where(History.id_entity == company.id).order_by(History.id)
    return [m for m in db.scalars(query) if m]


def test_ac80_upload_list_and_download(
    client: TestClient, db: Session, company: Customer, storage: Path
) -> None:
    api = login(client, "luca")

    response = upload(api, company, "Offerta più recente.PDF")

    assert response.status_code == 201
    item = response.json()
    assert (item["name"], item["size"], item["available"], item["uploaded_by"]) == (
        "Offerta più recente.PDF",
        len(PDF),
        True,
        "luca",
    )
    assert api.get(url(company)).json() == [item]
    assert api.get(f"/api/v1/companies/{company.id}").json()["counts"]["attachments"] == 1
    [file] = stored(storage)
    assert file.suffix == ".pdf"
    assert "Offerta" not in file.name
    download = api.get(f"{url(company, item['id'])}/file")
    assert download.content == PDF
    assert download.headers["content-type"] == "application/octet-stream"
    assert download.headers["content-disposition"] == (
        'attachment; filename="Offerta piu recente.PDF"; '
        "filename*=UTF-8''Offerta%20pi%C3%B9%20recente.PDF"
    )
    assert download.headers["cache-control"] == "no-store"
    assert download.headers["x-content-type-options"] == "nosniff"
    assert messages(db, company) == ["Added attachment"]


def test_fr80_newest_first(client: TestClient, db: Session, company: Customer) -> None:
    api = login(client, "anna")
    row(db, company, "old.pdf")
    upload(api, company, "new.pdf")

    assert [i["name"] for i in api.get(url(company)).json()] == ["new.pdf", "vecchio.pdf"]


@pytest.mark.parametrize(
    ("name", "data", "code"),
    [
        ("vuoto.pdf", b"", "empty_file"),
        ("grande.pdf", b"x" * 11, "file_too_big"),
        ("virus.exe", PDF, "type_not_allowed"),
        ("pagina.html", PDF, "type_not_allowed"),
        ("senza_estensione", PDF, "type_not_allowed"),
    ],
)
def test_ac80_refused_files_leave_nothing(
    client: TestClient,
    db: Session,
    company: Customer,
    storage: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    data: bytes,
    code: str,
) -> None:
    monkeypatch.setattr(attachments, "MAX_BYTES", 10 if code == "file_too_big" else 100)
    api = login(client, "anna")

    response = upload(api, company, name, data)

    assert response.status_code == 422
    assert response.json()["detail"] == {"code": code}
    assert stored(storage) == []
    assert api.get(url(company)).json() == []
    assert messages(db, company) == []


def test_fr80_the_limit_is_20_mb_included(client: TestClient, company: Customer) -> None:
    assert attachments.MAX_BYTES == 20 * 1024 * 1024
    api = login(client, "anna")

    assert upload(api, company, data=b"x" * attachments.MAX_BYTES).status_code == 201
    assert upload(api, company, data=b"x" * (attachments.MAX_BYTES + 1)).status_code == 422


@pytest.mark.parametrize(
    ("received", "expected"),
    [
        ("../../etc/passwd.txt", "passwd.txt"),
        ("C:\\Users\\a\\offerta.pdf", "offerta.pdf"),
        ('a"b<c>.pdf\r\n', "abc.pdf"),
        ("a" * 150 + ".docx", "a" * 95 + ".docx"),
        ("..", "allegato"),
    ],
)
def test_fr80_names_are_cleaned(received: str, expected: str) -> None:
    assert attachments.clean_name(received) == expected


def test_ac80_who_sees_and_who_edits(
    client: TestClient, db: Session, company: Customer, storage: Path
) -> None:
    other = make_customer(db, "Other", assigned_user="anna")
    item = row(db, company, "old.pdf")
    storage.mkdir()
    (storage / "old.pdf").write_bytes(PDF)
    file_url = f"{url(company, item.id)}/file"

    assert client.get(url(company)).status_code == 401
    assert client.get(file_url).status_code == 401
    assert upload(client, company).status_code == 401

    api = login(client, "luca")
    assert api.get(url(other)).status_code == 404
    assert api.get(f"{url(other, item.id)}/file").status_code == 404
    assert upload(api, other).status_code == 404
    assert api.get(file_url).status_code == 200


def test_ac80_read_all_downloads_but_does_not_upload(
    client: TestClient, db: Session, company: Customer
) -> None:
    make_user(db, "vera", perms=int(Permission.READ_ALL))
    api = login(client, "vera")

    assert api.get(url(company)).status_code == 200
    assert upload(api, company).status_code == 403


def test_fr80_rows_of_the_old_crm(
    client: TestClient, db: Session, company: Customer, storage: Path
) -> None:
    """The file may be missing, and the stored path cannot point outside the folder."""
    outside = storage.parent / "secret.pdf"
    outside.write_bytes(b"secret")
    missing = row(db, company, "gone.pdf")
    escaping = row(db, company, "../secret.pdf")
    api = login(client, "anna")

    items = api.get(url(company)).json()

    assert [(i["available"], i["size"]) for i in items] == [(False, None), (False, None)]
    for item in (missing, escaping):
        response = api.get(f"{url(company, item.id)}/file")
        assert response.status_code == 404
        assert response.json()["detail"] == "file_not_available"
    assert api.delete(url(company, escaping.id)).status_code == 204
    assert api.delete(url(company, missing.id)).status_code == 204
    assert outside.exists()


def test_ac80b_delete_removes_row_and_file(
    client: TestClient, db: Session, company: Customer, storage: Path
) -> None:
    api = login(client, "anna")
    attachment_id = upload(api, company).json()["id"]

    assert api.delete(url(company, attachment_id)).status_code == 204

    assert api.get(url(company)).json() == []
    assert stored(storage) == []
    assert messages(db, company) == ["Added attachment", "Deleted attachment"]
    assert api.delete(url(company, attachment_id)).status_code == 404


def test_ac80b_only_who_can_delete(
    client: TestClient, db: Session, company: Customer, storage: Path
) -> None:
    api = login(client, "luca")
    attachment_id = upload(api, company).json()["id"]

    assert api.delete(url(company, attachment_id)).status_code == 403
    assert len(stored(storage)) == 1


def test_fr80_the_attachment_of_another_company_is_not_found(
    client: TestClient, db: Session, company: Customer
) -> None:
    other = make_customer(db, "Other")
    item = row(db, other, "x.pdf")
    api = login(client, "anna")

    assert api.delete(url(company, item.id)).status_code == 404
    assert api.get(f"{url(company, item.id)}/file").status_code == 404


def test_fr80_a_file_used_by_two_rows_stays(
    client: TestClient, db: Session, company: Customer, storage: Path
) -> None:
    storage.mkdir()
    (storage / "shared.pdf").write_bytes(PDF)
    first = row(db, company, "shared.pdf")
    second = row(db, company, "shared.pdf")
    api = login(client, "anna")

    api.delete(url(company, first.id))
    assert (storage / "shared.pdf").exists()
    api.delete(url(company, second.id))
    assert stored(storage) == []


def test_ac80c_deleting_the_company_removes_its_files_only(
    client: TestClient, db: Session, company: Customer, storage: Path
) -> None:
    other = make_customer(db, "Other")
    api = login(client, "anna")
    upload(api, company, "one.pdf")
    upload(api, company, "two.pdf")
    upload(api, other, "kept.pdf", b"kept")

    summary = api.get(f"/api/v1/companies/{company.id}/deletion-summary").json()
    assert summary["attachments"] == 2
    assert api.delete(f"/api/v1/companies/{company.id}").status_code == 204

    assert [p.read_bytes() for p in stored(storage)] == [b"kept"]

"""FR-40 / FR-94: PDF of a proposal generated from the HTML template."""

from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models.lookup import Setting
from app.models.proposal import Proposal, ProposalItem
from app.services.company_proposals import to_read
from app.services.proposal_pdf import footer_lines, format_eur, logo_size, render_html
from tests.factories import PASSWORD, make_customer, make_user


def _login(client: TestClient, username: str) -> None:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200


def _text(content: bytes) -> str:
    return " ".join(page.extract_text() for page in PdfReader(BytesIO(content)).pages)


def _proposal(db: Session, customer_id: int, description: str = "Servizi 2027") -> Proposal:
    proposal = Proposal(
        id_customer=customer_id,
        status="proposal",
        insert_date=date(2026, 12, 21),
        description=description,
        payment_details="Bonifico 30 gg",
        notes="Offerta valida 30 giorni",
    )
    proposal.items = [
        ProposalItem(
            code="OOT - DOM",
            description="Domiciliazione",
            amount=Decimal("1200.00"),
            discount=Decimal("120.00"),
        ),
        ProposalItem(code="ATT", description="Attivazione", amount=Decimal("150"), discount=0),
    ]
    db.add(proposal)
    db.flush()
    return proposal


def test_fr40_proposal_pdf(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    acme = make_customer(db, "Acme Srl", assigned_user="anna", city="Brescia", vat="01234567890")
    db.add(
        Setting(
            name="FOOTER_TEXT",
            value="<p>313 Group srl<br />Via Aldo Moro 13&nbsp;- Brescia</p>",
            category="LAYOUT",
        )
    )
    proposal = _proposal(db, acme.id)
    _login(client, "anna")

    response = client.get(f"/api/v1/companies/{acme.id}/proposals/{proposal.id}/pdf")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == (
        f'inline; filename="preventivo-{proposal.id}.pdf"'
    )
    assert response.content.startswith(b"%PDF")
    text = _text(response.content)
    for expected in (
        "Preventivo / Ordine",
        "Acme Srl",
        "Brescia",
        "01234567890",
        "21/12/2026",
        "Domiciliazione",
        "SCONTO: Domiciliazione",
        "1.200,00",
        "120,00",
        "1.230,00",  # 1200 + 150 - 120
        "IVA esclusa",
        "Bonifico 30 gg",
        "Offerta valida 30 giorni",
        "Data di accettazione",
        "313 Group srl",
        "Via Aldo Moro 13 - Brescia",
    ):
        assert expected in text, expected


def test_fr43_proposal_pdf_in_english(client: TestClient, db: Session) -> None:
    make_user(db, "admin", admin=True)
    acme = make_customer(db, "Acme Srl")
    proposal = _proposal(db, acme.id)
    _login(client, "admin")
    response = client.get(f"/api/v1/companies/{acme.id}/proposals/{proposal.id}/pdf?lang=en")
    assert response.status_code == 200
    assert f'filename="proposal-{proposal.id}.pdf"' in response.headers["content-disposition"]
    text = _text(response.content)
    assert "Proposal / Order" in text
    assert "1,230.00" in text
    assert (
        client.get(f"/api/v1/companies/{acme.id}/proposals/{proposal.id}/pdf?lang=de").status_code
        == 422
    )


def test_fr_auth_01_pdf_of_a_hidden_company(client: TestClient, db: Session) -> None:
    make_user(db, "anna")
    hidden = make_customer(db, "Altrui", assigned_user="luca")
    mine = make_customer(db, "Mia", assigned_user="anna")
    proposal = _proposal(db, hidden.id)
    _login(client, "anna")
    assert (
        client.get(f"/api/v1/companies/{hidden.id}/proposals/{proposal.id}/pdf").status_code == 404
    )
    # A proposal of another company is not reachable through a visible one.
    assert client.get(f"/api/v1/companies/{mine.id}/proposals/{proposal.id}/pdf").status_code == 404


def test_fr40_user_text_is_escaped(db: Session) -> None:
    acme = make_customer(db, "Acme <b>")
    proposal = _proposal(db, acme.id, description='<img src="http://example.com/x.png">')
    document = render_html(to_read(proposal), acme, {}, "it", logo=None)
    assert "<img" not in document
    assert "&lt;img src=&#34;http://example.com/x.png&#34;&gt;" in document
    assert "Acme &lt;b&gt;" in document


def test_fr94_footer_keeps_only_text() -> None:
    assert footer_lines(
        '<p>313 Group srl<br />\r\nVia Aldo Moro 13&nbsp;-&nbsp; <a href="x">www</a></p>\r\n'
        '<img src="http://example.com/t.png"><p></p>'
    ) == ["313 Group srl", "Via Aldo Moro 13 - www"]


def test_fr40_amounts_in_euro() -> None:
    assert format_eur(Decimal("1230.5"), "it") == "€\u00a01.230,50"
    assert format_eur(Decimal("1230.5"), "en") == "€\u00a01,230.50"


def test_fr94_logo_fits_its_box(tmp_path: Path) -> None:
    def size(width: int, height: int) -> tuple[float, float] | None:
        Image.new("RGB", (width, height)).save(tmp_path / "logo.png")
        return logo_size(tmp_path / "logo.png")

    assert size(2000, 2000) == (18, 18)
    assert size(4000, 100) == (120, 3)
    assert size(48, 24) == (12.7, 6.35)  # not enlarged
    (tmp_path / "logo.png").write_bytes(b"broken")
    assert logo_size(tmp_path / "logo.png") is None
    assert logo_size(None) is None


def test_fr94_logo_from_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import get_settings
    from app.services.proposal_pdf import logo_path

    logo_dir = tmp_path / "layout" / "logo"
    logo_dir.mkdir(parents=True)
    (logo_dir / "logo.png").write_bytes(b"png")
    (tmp_path / "secret.png").write_bytes(b"png")
    monkeypatch.setattr(get_settings(), "storage_dir", tmp_path)
    assert logo_path({"LOGO": "logo.png"}) == (logo_dir / "logo.png").resolve()
    # Only a file name of the logo folder, and only images.
    assert logo_path({"LOGO": "../../secret.png"}) is None
    assert logo_path({"LOGO": "missing.png"}) is None
    assert logo_path({"LOGO": "logo.svg"}) is None
    assert logo_path({}) is None

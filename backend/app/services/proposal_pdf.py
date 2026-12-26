"""FR-40 / FR-94: PDF of a proposal (GENERATED mode), rendered from an HTML template.

The layout follows the legacy document (crm-php proposals/print.php): logo, customer and
order boxes, items with a discount line under the discounted ones, total without taxes,
payment details, notes, acceptance date and signature box, footer with the page number.
Colours, footer text and logo come from the LAYOUT settings of the legacy `settings` table.
"""

import html
import re
from base64 import b64encode
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Any, Literal

from fastapi import HTTPException, status
from jinja2 import Environment, PackageLoader, select_autoescape
from PIL import Image
from sqlalchemy.orm import Session
from xhtml2pdf import pisa  # type: ignore[import-untyped]

from app.core.clock import now_local
from app.core.config import get_settings
from app.models.customer import Customer
from app.models.user import User
from app.repositories import proposals as repo
from app.repositories import settings as settings_repo
from app.schemas.proposal import CompanyProposalItem, ProposalItemRead
from app.services.company_detail import load_visible
from app.services.company_proposals import to_read

PdfLanguage = Literal["it", "en"]

LAYOUT_CATEGORY = "LAYOUT"
# Logo uploaded in the settings page of this application. The legacy `LOGO` setting names a file
# in the folder of the legacy app: it is only read, or its PDFs would lose the logo (FR-94).
LOGO_SETTING = "LOGO_MANAGE2"
# Legacy LAYOUT setting -> template colour, with the 313 Group palette (SPEC 10.1) as default.
LAYOUT_COLOURS = {
    "header1_bg": ("HEADER1_BGCOLOR", "#1F52A0"),
    "header1_fg": ("HEADER1_FGCOLOR", "#FFFFFF"),
    "header2_bg": ("HEADER2_BGCOLOR", "#DCE6F5"),
    "header2_fg": ("HEADER2_FGCOLOR", "#000000"),
    "items_bg": ("ITEMS_BGCOLOR", "#FFFFFF"),
    "items_fg": ("ITEMS_FGCOLOR", "#222222"),
    "footer_bg": ("FOOTER_BGCOLOR", "#1F52A0"),
    "footer_fg": ("FOOTER_FGCOLOR", "#FFFFFF"),
}
HEX_COLOUR = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}")
_LOGO_NAME = re.compile(r"[\w.-]+\.(?:png|jpe?g)", re.IGNORECASE)
_LOGO_URI = "logo:proposal"
_LOGO_BOX = (120, 18)  # mm

# Texts of the document, from the legacy translations (crm-php i18n/locale/it_IT).
TEXTS: dict[str, dict[str, Any]] = {
    "it": {
        "title": "Preventivo / Ordine",
        "customer": "Cliente",
        "company": "Ragione sociale",
        "address": "Indirizzo",
        "zip": "CAP",
        "city": "Città",
        "vat_cf": "P.IVA / C.F.",
        "telephone": "Telefono",
        "contact": "Contatto",
        "order": "Ordine",
        "date": "Data",
        "number": "Numero",
        "description": "Descrizione",
        "details": "Dettagli ordine",
        "code": "Codice",
        "item": "Descrizione",
        "amount": "Importo",
        "discount": "SCONTO",
        "total": "TOTALE",
        "taxes_excluded": "IVA esclusa",
        "payment_details": "Dettagli pagamento",
        "notes": "Note aggiuntive",
        "acceptance_date": "Data di accettazione",
        "acknowledgement": (
            "Per riconoscimento del debito e accettazione",
            "delle condizioni generali",
        ),
        "signature": "Firma e timbro",
        "page": "Pagina",
        "filename": "preventivo",
    },
    "en": {
        "title": "Proposal / Order",
        "customer": "Customer",
        "company": "Company",
        "address": "Address",
        "zip": "ZIP",
        "city": "City",
        "vat_cf": "VAT / Fiscal code",
        "telephone": "Telephone",
        "contact": "Contact",
        "order": "Order",
        "date": "Date",
        "number": "Number",
        "description": "Description",
        "details": "Order details",
        "code": "Code",
        "item": "Description",
        "amount": "Amount",
        "discount": "DISCOUNT",
        "total": "TOTAL",
        "taxes_excluded": "taxes not included",
        "payment_details": "Payment details",
        "notes": "Additional notes",
        "acceptance_date": "Acceptance date",
        "acknowledgement": ("For recognition of the debt and acceptance", "of the general terms"),
        "signature": "Signature and stamp",
        "page": "Page",
        "filename": "proposal",
    },
}

_templates = Environment(
    loader=PackageLoader("app", "templates"),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


@dataclass(frozen=True)
class ProposalPdf:
    content: bytes
    filename: str


def format_eur(value: Decimal, lang: PdfLanguage) -> str:
    """ "€ 1.200,50" in Italian, "€ 1,200.50" in English."""
    text = f"{value:,.2f}"
    if lang == "it":
        text = text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    return f"€\u00a0{text}"


def format_date(value: date | None) -> str:
    return value.strftime("%d/%m/%Y") if value else ""


def footer_lines(footer_html: str) -> list[str]:
    """FOOTER_TEXT is HTML written in the legacy settings page: only its text is kept, line by
    line, so that no markup or remote resource of the setting reaches the PDF."""
    text = re.sub(r"<\s*br\s*/?\s*>|</\s*(?:p|div|li)\s*>", "\n", footer_html, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]*>", "", text)).replace("\xa0", " ")
    return [line for line in (" ".join(part.split()) for part in text.splitlines()) if line]


def layout_colours(layout: dict[str, str]) -> dict[str, str]:
    colours = {}
    for key, (setting, default) in LAYOUT_COLOURS.items():
        value = layout.get(setting, "").strip()
        colours[key] = value if HEX_COLOUR.fullmatch(value) else default
    return colours


def logo_dir() -> Path:
    return get_settings().storage_dir / "layout" / "logo"


def logo_path(layout: dict[str, str]) -> Path | None:
    for setting in (LOGO_SETTING, "LOGO"):
        name = layout.get(setting, "").strip()
        path = logo_dir() / name
        if _LOGO_NAME.fullmatch(name) and path.is_file():
            return path.resolve()
    return None


def logo_size(logo: Path | None) -> tuple[float, float] | None:
    """Width and height in mm: the image is reduced to its box, never enlarged past 96 dpi.
    Computed here because xhtml2pdf ignores `max-height`."""
    if logo is None:
        return None
    try:
        with Image.open(logo) as image:
            width, height = image.size
    except OSError:
        return None
    scale = min(25.4 / 96, _LOGO_BOX[0] / width, _LOGO_BOX[1] / height)
    return round(width * scale, 2), round(height * scale, 2)


def _company(company: Customer) -> dict[str, str]:
    contact = " ".join(p for p in (company.contact_first_name, company.contact) if p)
    return {
        "company": company.company or "",
        "address": company.address or "",
        "zip": company.zip or "",
        "city": company.city or "",
        "province": company.country or "",
        "vat": company.vat or "",
        "cf": company.cf or "",
        "telephone": company.telephone or "",
        "contact": contact,
    }


def render_html(
    proposal: CompanyProposalItem,
    company: Customer,
    layout: dict[str, str],
    lang: PdfLanguage,
    *,
    logo: tuple[float, float] | None,
) -> str:
    return _templates.get_template("proposal.html").render(
        lang=lang,
        t=TEXTS[lang],
        proposal=proposal,
        company=_company(company),
        insert_date=format_date(proposal.insert_date),
        colors=layout_colours(layout),
        footer_lines=footer_lines(layout.get("FOOTER_TEXT", "")),
        logo=_LOGO_URI if logo else None,
        logo_size=logo,
        eur=lambda value: format_eur(value, lang),
    )


def to_pdf(document: str, logo: Path | None) -> bytes:
    def resources(uri: str, _rel: str) -> str:
        # Only the configured logo can be loaded: never a file or URL named by the data.
        if uri == _LOGO_URI and logo is not None:
            # As data: xhtml2pdf refuses the files outside the working folder of the service,
            # where the storage folder of the production server is.
            kind = "png" if logo.suffix.lower() == ".png" else "jpeg"
            return f"data:image/{kind};base64,{b64encode(logo.read_bytes()).decode()}"
        raise ValueError("resource not allowed")

    output = BytesIO()
    result = pisa.CreatePDF(document, dest=output, encoding="utf-8", link_callback=resources)
    if result.err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="pdf_generation_failed"
        )
    return output.getvalue()


def proposal_pdf(
    db: Session, user: User, company_id: int, proposal_id: int, lang: PdfLanguage
) -> ProposalPdf:
    """Whoever sees the company can download the PDF of its proposals (FR-AUTH-01)."""
    company = load_visible(db, user, company_id)
    proposal = repo.get_for_company(db, company.id, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="proposal_not_found")
    layout = settings_repo.category(db, LAYOUT_CATEGORY)
    logo = logo_path(layout)
    document = render_html(to_read(proposal), company, layout, lang, logo=logo_size(logo))
    return ProposalPdf(
        content=to_pdf(document, logo),
        filename=f"{TEXTS[lang]['filename']}-{proposal.id}.pdf",
    )


def sample_pdf(db: Session, lang: PdfLanguage) -> ProposalPdf:
    """FR-94: the saved layout on made-up data, to check it from the settings page."""
    company = Customer(
        company="Azienda di esempio Srl",
        address="Via Roma 1",
        zip="25100",
        city="Brescia",
        country="BS",
        vat="01234567890",
        telephone="030 000000",
        contact_first_name="Mario",
        contact="Rossi",
    )
    item = ProposalItemRead(
        code="ESEMPIO",
        description="Servizio di esempio",
        amount=Decimal("1200"),
        discount=Decimal("120"),
    )
    proposal = CompanyProposalItem(
        id=0,
        status="proposal",
        insert_date=now_local().date(),
        order_date=None,
        invoice_date=None,
        description="Anteprima del layout",
        payment_details="Bonifico bancario 30 giorni",
        notes="",
        invoice="",
        invoice_name="",
        items=[item],
        amount=item.amount,
        discount=item.discount,
        total=item.amount - item.discount,
    )
    layout = settings_repo.category(db, LAYOUT_CATEGORY)
    logo = logo_path(layout)
    document = render_html(proposal, company, layout, lang, logo=logo_size(logo))
    return ProposalPdf(content=to_pdf(document, logo), filename="anteprima.pdf")

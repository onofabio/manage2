"""Headers and labels of the company export, as the user reads them on screen (frontend i18n)."""

from app.schemas.company_export import ExportField as F

_HEADERS: dict[F, tuple[str, str]] = {
    F.company: ("Ragione sociale", "Company name"),
    F.contact: ("Contatto", "Contact"),
    F.legal_status: ("Forma giuridica", "Legal form"),
    F.type: ("Tipo", "Type"),
    F.active: ("Attiva", "Active"),
    F.status: ("Status", "Status"),
    F.priority: ("Priorità", "Priority"),
    F.assigned_users: ("Assegnato a", "Assigned to"),
    F.referrer: ("Segnalatore", "Referrer"),
    F.vat: ("P.IVA", "VAT number"),
    F.cf: ("Codice fiscale", "Tax code"),
    F.employees: ("Dipendenti", "Employees"),
    F.revenue: ("Fatturato", "Revenue"),
    F.address: ("Indirizzo", "Address"),
    F.zip: ("CAP", "Postcode"),
    F.city: ("Città", "City"),
    F.province: ("Provincia", "Province"),
    F.nation: ("Nazione", "Country"),
    F.telephone: ("Telefono", "Phone"),
    F.fax: ("Fax", "Fax"),
    F.email: ("Email", "Email"),
    F.pec: ("PEC", "Certified email (PEC)"),
    F.url: ("Sito web", "Website"),
    F.contact_title: ("Titolo contatto", "Contact title"),
    F.contact_first_name: ("Nome contatto", "Contact first name"),
    F.contact_last_name: ("Cognome contatto", "Contact last name"),
    F.contact_role: ("Ruolo contatto", "Contact role"),
    F.contact_email: ("Email contatto", "Contact email"),
    F.contact_phone: ("Cellulare contatto", "Contact mobile"),
    F.contact_opt_out: ("Opt-out contatto", "Contact opt-out"),
    F.notes: ("Note", "Notes"),
    F.insert_datetime: ("Inserita il", "Added on"),
    F.last_update_datetime: ("Ultima modifica", "Last change"),
    F.proposal_count: ("Preventivi", "Proposals"),
    F.note_count: ("Numero di note", "Number of notes"),
    F.reminder_count: ("Promemoria aperti", "Open reminders"),
}
_OPERATIONAL = ("sede operativa", "operational office")

TYPES = {
    "customer": ("Cliente", "Customer"),
    "lead": ("Lead", "Lead"),
    "prospect": ("Prospect", "Prospect"),
    "other": ("Altro", "Other"),
}
PRIORITIES = {"High": ("Alta", "High"), "Normal": ("Normale", "Normal"), "Low": ("Bassa", "Low")}
STATUSES = {
    "To contact": ("Da contattare", "To contact"),
    "Contacted": ("Contattato", "Contacted"),
    "Contact in future": ("Da ricontattare", "Contact in future"),
    "Budgeted": ("Preventivato", "Budgeted"),
    "Closing": ("In chiusura", "Closing"),
    "Goal": ("Acquisito", "Won"),
    "Lost": ("Perso", "Lost"),
    "Not interesting": ("Non interessato", "Not interested"),
}
_YES_NO = (("Sì", "No"), ("Yes", "No"))
_FILE_NAMES = ("aziende", "companies")


def _index(locale: str) -> int:
    return 1 if locale == "en" else 0


def header(field: F, locale: str) -> str:
    index = _index(locale)
    base = field.value.removesuffix("_operational")
    if base != field.value:
        return f"{_HEADERS[F(base)][index]} ({_OPERATIONAL[index]})"
    return _HEADERS[field][index]


def label(labels: dict[str, tuple[str, str]], value: str, locale: str) -> str:
    """Values outside the fixed lists (legacy data) stay as they are."""
    return labels[value][_index(locale)] if value in labels else value


def yes_no(value: bool, locale: str) -> str:
    yes, no = _YES_NO[_index(locale)]
    return yes if value else no


def file_name(locale: str) -> str:
    return _FILE_NAMES[_index(locale)]

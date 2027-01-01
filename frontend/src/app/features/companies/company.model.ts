export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface CompanyListItem {
  id: number;
  company: string;
  contact: string;
  city: string;
  province: string;
  nation: string;
  status: string;
  priority: string;
  type: string;
  active: boolean;
  assigned_users: string[];
  insert_datetime: string | null;
  proposal_count: number;
  reminder_count: number;
  note_count: number;
  /** FR-AUTH-02: quick actions (new note) are offered only on editable companies. */
  can_edit: boolean;
}

export type CompanySortField =
  | 'company'
  | 'contact'
  | 'city'
  | 'province'
  | 'nation'
  | 'status'
  | 'assigned_users'
  | 'insert_datetime'
  | 'proposal_count';

export type SortDirection = 'asc' | 'desc';

/** FR-11 search and FR-12 filters. Empty string = no filter. */
export interface CompanyFilters {
  search: string;
  active: '' | 'true' | 'false';
  type: string;
  assigned_user: string;
  priority: string;
  status: string;
  telephone: string;
  vat: string;
  referrer: string;
}

export interface CompanyListQuery extends CompanyFilters {
  page: number;
  page_size: number;
  sort: CompanySortField;
  direction: SortDirection;
}

export type ExportFormat = 'xlsx' | 'csv';

export interface CompanyFilterOptions {
  types: string[];
  statuses: string[];
  priorities: string[];
  referrers: { id: number; value: string }[];
  users: string[];
  /** Users removed from Manage but still assigned to some company (admins only). */
  former_users: string[];
}

export const EMPTY_FILTERS: CompanyFilters = {
  search: '',
  active: '',
  type: '',
  assigned_user: '',
  priority: '',
  status: '',
  telephone: '',
  vat: '',
  referrer: '',
};

export const DEFAULT_QUERY: CompanyListQuery = {
  ...EMPTY_FILTERS,
  page: 1,
  page_size: 100,
  sort: 'company',
  direction: 'asc',
};

/** Fixed status list of the legacy app (backend: CUSTOMER_STATUSES). */
export const KNOWN_STATUSES: ReadonlySet<string> = new Set([
  'To contact',
  'Contacted',
  'Contact in future',
  'Budgeted',
  'Closing',
  'Goal',
  'Lost',
  'Not interesting',
]);

/** Fields of the "Dati generali" form (backend CompanyWrite). No field is mandatory. */
export interface CompanyData {
  company: string;
  legal_status: string;
  type: string;
  active: boolean;
  assigned_users: string[];
  referrer: number | null;
  status: string;
  priority: string;
  vat: string;
  cf: string;
  url: string;
  address: string;
  zip: string;
  city: string;
  province: string;
  nation: string;
  telephone: string;
  fax: string;
  email: string;
  pec: string;
  address_operational: string;
  zip_operational: string;
  city_operational: string;
  province_operational: string;
  nation_operational: string;
  telephone_operational: string;
  fax_operational: string;
  email_operational: string;
  pec_operational: string;
  employees: string;
  revenue: string;
  contact_title: string;
  contact_first_name: string;
  contact_last_name: string;
  contact_role: string;
  contact_email: string;
  contact_phone: string;
  notes: string;
}

export interface CompanyCounts {
  contacts: number;
  notes: number;
  reminders: number;
  proposals: number;
  attachments: number;
}

export interface Company extends CompanyData {
  id: number;
  insert_datetime: string | null;
  last_update_datetime: string | null;
  counts: CompanyCounts;
  can_edit: boolean;
  /** FR-AUTH-03: may delete the records of the company (notes for now). */
  can_delete: boolean;
}

/** FR-19: records deleted with a company, closed reminders and those of its contacts included. */
export interface CompanyDeletionSummary {
  contacts: number;
  proposals: number;
  /** Already counted in `proposals`. */
  orders_and_invoices: number;
  notes: number;
  reminders: number;
  attachments: number;
}

export interface CompanyFormOptions {
  types: string[];
  statuses: string[];
  priorities: string[];
  legal_statuses: string[];
  referrers: { id: number; value: string }[];
  users: string[];
}

export const EMPTY_COMPANY: CompanyData = {
  company: '',
  legal_status: '',
  type: 'other',
  active: true,
  assigned_users: [],
  referrer: null,
  status: '',
  priority: 'Normal',
  vat: '',
  cf: '',
  url: '',
  address: '',
  zip: '',
  city: '',
  province: '',
  nation: '',
  telephone: '',
  fax: '',
  email: '',
  pec: '',
  address_operational: '',
  zip_operational: '',
  city_operational: '',
  province_operational: '',
  nation_operational: '',
  telephone_operational: '',
  fax_operational: '',
  email_operational: '',
  pec_operational: '',
  employees: '',
  revenue: '',
  contact_title: '',
  contact_first_name: '',
  contact_last_name: '',
  contact_role: '',
  contact_email: '',
  contact_phone: '',
  notes: '',
};

/** Row of the "Contatti" tab of the company page. */
export interface CompanyContact {
  id: number;
  key_contact: boolean;
  title: string;
  first_name: string;
  last_name: string;
  role: string;
  email: string;
  phone: string;
  mobile: string;
  office_phone: string;
  office_phone2: string;
  email2: string;
  website: string;
  note: string;
  opt_out: boolean;
  reminder_count: number;
}

/** Editable fields of a contact (backend CompanyContactWrite). No field is mandatory. */
export type CompanyContactData = Omit<CompanyContact, 'id' | 'key_contact' | 'reminder_count'>;

export const EMPTY_CONTACT: CompanyContactData = {
  title: '',
  first_name: '',
  last_name: '',
  role: '',
  email: '',
  email2: '',
  phone: '',
  mobile: '',
  office_phone: '',
  office_phone2: '',
  website: '',
  note: '',
  opt_out: false,
};

/** Row of `noteTypes`: `text` is the legacy English label, translated with `notes.types.*`. */
export interface NoteType {
  id: number;
  text: string;
}

/** Note of the "Note" tab (FR-70). Dates are naive Europe/Rome time. */
export interface CompanyNote {
  id: number;
  note_type: number;
  note_type_text: string;
  text: string;
  user: string;
  note_datetime: string | null;
  insert_datetime: string | null;
  last_update_datetime: string | null;
}

/** Editable fields of a note (backend CompanyNoteWrite). */
export interface CompanyNoteData {
  note_type: number;
  text: string;
  /** `YYYY-MM-DDTHH:mm`; null = now. */
  note_datetime: string | null;
}

/** Row of `reminderTypes`: `text` is the legacy English label, translated with `reminders.types.*`. */
export interface ReminderType {
  id: number;
  text: string;
}

/** Values for the reminder form (backend ReminderOptions). */
export interface ReminderOptions {
  types: ReminderType[];
  users: string[];
}

/** Reminder of the "Promemoria" tab (FR-60). Dates are naive Europe/Rome time. */
export interface CompanyReminder {
  id: number;
  reminder_type: number;
  reminder_type_text: string;
  /** Without the legacy " - Azienda: ..." suffix (FR-61). */
  text: string;
  due_datetime: string | null;
  /** Minutes of notice before the due date; -1 = no notice. */
  alert: number;
  users: string[];
  creator_user: string;
  closed: boolean;
  insert_datetime: string | null;
  last_update_datetime: string | null;
}

/** Editable fields of a reminder (backend CompanyReminderWrite). */
export interface CompanyReminderData {
  reminder_type: number;
  text: string;
  /** `YYYY-MM-DDTHH:mm` */
  due_datetime: string;
  alert: number;
  users: string[];
}

/** Row of the `proposalProducts` catalogue (FR-46). */
export interface ProposalProduct {
  id: number;
  code: string;
  description: string;
}

/** FR-41 lifecycle. Legacy rows may hold another value: they are shown as they are. */
export type ProposalStatus = 'proposal' | 'order' | 'invoice';

/** Amounts are decimal strings with two digits ("1200.50"): never floats. */
export interface ProposalItem {
  code: string;
  description: string;
  amount: string;
  discount: string;
}

/** Proposal of the "Preventivi e ordini" tab (FR-40). Dates are `YYYY-MM-DD`. */
export interface CompanyProposal {
  id: number;
  status: ProposalStatus | string;
  insert_date: string | null;
  order_date: string | null;
  invoice_date: string | null;
  description: string;
  payment_details: string;
  notes: string;
  /** Invoice number; empty = missing (FR-42). */
  invoice: string;
  /** Name of the invoice PDF uploaded with the legacy app. */
  invoice_name: string;
  items: ProposalItem[];
  amount: string;
  discount: string;
  /** amount - discount: the discount of an item is an amount in euro. */
  total: string;
}

/** Editable fields of a proposal (backend CompanyProposalWrite). */
export interface CompanyProposalData {
  description: string;
  payment_details: string;
  notes: string;
  items: ProposalItem[];
}

/** FR-80: an attachment of the company. */
export interface CompanyAttachment {
  id: number;
  name: string;
  /** Bytes; null when the file is no longer on the server. */
  size: number | null;
  available: boolean;
  uploaded_by: string;
  insert_datetime: string;
}

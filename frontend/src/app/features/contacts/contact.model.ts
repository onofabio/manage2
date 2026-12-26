import { CompanyContact, CompanyContactData, SortDirection } from '../companies/company.model';

/** Row of the contacts page (backend ContactListItem). */
export interface ContactListItem extends CompanyContact {
  /** null = no company. */
  company_id: number | null;
  company: string;
  /** FR-AUTH-02 */
  can_edit: boolean;
  /** FR-AUTH-03 */
  can_delete: boolean;
}

/** Backend ContactWrite. */
export interface ContactData extends CompanyContactData {
  company_id: number | null;
}

/** Company a contact can be linked to. */
export interface ContactCompany {
  id: number;
  company: string;
}

export type ContactSortField =
  'name' | 'company' | 'role' | 'email' | 'phone' | 'mobile' | 'reminder_count';

type YesNo = '' | 'true' | 'false';

/** FR-30 search and filters. Empty string = no filter. */
export interface ContactFilters {
  search: string;
  assigned_user: string;
  has_company: YesNo;
  key_contact: YesNo;
  opt_out: YesNo;
}

export interface ContactListQuery extends ContactFilters {
  page: number;
  page_size: number;
  sort: ContactSortField;
  direction: SortDirection;
}

export const EMPTY_CONTACT_FILTERS: ContactFilters = {
  search: '',
  assigned_user: '',
  has_company: '',
  key_contact: '',
  opt_out: '',
};

export const DEFAULT_CONTACT_QUERY: ContactListQuery = {
  ...EMPTY_CONTACT_FILTERS,
  page: 1,
  page_size: 100,
  sort: 'name',
  direction: 'asc',
};

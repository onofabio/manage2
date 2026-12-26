import { IconName } from '../../../shared/icon/icon';
import { CompanyCounts } from '../company.model';

export interface CompanyTab {
  /** Child route under /companies/:id */
  path: string;
  label: string;
  icon: IconName;
  /** Counter shown on the tab, from Company.counts */
  count?: keyof CompanyCounts;
}

/**
 * FR-14: sections of the company page, in display order. To add an entity, build its
 * component and add it to `builtTabs` in companies.routes.ts.
 */
export const COMPANY_TABS: readonly CompanyTab[] = [
  { path: 'general', label: 'companies.tabs.general', icon: 'general' },
  { path: 'contacts', label: 'companies.tabs.contacts', icon: 'contact', count: 'contacts' },
  { path: 'notes', label: 'companies.tabs.notes', icon: 'note', count: 'notes' },
  { path: 'reminders', label: 'companies.tabs.reminders', icon: 'reminder', count: 'reminders' },
  { path: 'proposals', label: 'companies.tabs.proposals', icon: 'proposal', count: 'proposals' },
  {
    path: 'attachments',
    label: 'companies.tabs.attachments',
    icon: 'attachment',
    count: 'attachments',
  },
];

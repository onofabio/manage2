import { Injectable, computed, signal } from '@angular/core';

import { Company, CompanyContact, CompanyCounts } from '../company.model';

/**
 * State shared by the company page and its tabs (provided by CompanyDetail).
 * `company` is null while creating a new company.
 */
@Injectable()
export class CompanyContext {
  private readonly _company = signal<Company | null>(null);
  readonly company = this._company.asReadonly();
  readonly isNew = computed(() => this._company() === null);
  readonly canEdit = computed(() => this._company()?.can_edit ?? true);

  set(company: Company | null): void {
    this._company.set(company);
  }

  /** The key contact was edited in the Contatti tab: the company form shows the same data. */
  refreshKeyContact(contact: CompanyContact): void {
    this._company.update((company) =>
      company
        ? {
            ...company,
            contact_title: contact.title,
            contact_first_name: contact.first_name,
            contact_last_name: contact.last_name,
            contact_role: contact.role,
            contact_email: contact.email,
            contact_phone: contact.mobile,
          }
        : company,
    );
  }

  /** The key contact was deleted: the backend emptied its copy in the company (FR-18). */
  clearKeyContact(): void {
    this._company.update((company) =>
      company
        ? {
            ...company,
            contact_title: '',
            contact_first_name: '',
            contact_last_name: '',
            contact_role: '',
            contact_email: '',
            contact_phone: '',
          }
        : company,
    );
  }

  /** Adjust a tab counter after a related record was added or removed. */
  addToCount(key: keyof CompanyCounts, delta: number): void {
    this._company.update((company) =>
      company
        ? { ...company, counts: { ...company.counts, [key]: company.counts[key] + delta } }
        : company,
    );
  }
}

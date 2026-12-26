import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, effect, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NgTemplateOutlet } from '@angular/common';
import { FormControl, NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, of } from 'rxjs';

import { UserPicker } from '../../../shared/user-picker/user-picker';
import { CompanyContext } from '../company-detail/company-context';
import { CompaniesService } from '../companies.service';
import { CompanyData, EMPTY_COMPANY, KNOWN_STATUSES } from '../company.model';

type SaveError = 'duplicate_company' | 'duplicate_vat' | 'invalid' | 'forbidden' | 'generic';

/** Fields of the legal address that can be copied to the operational one. */
const ADDRESS_FIELDS = [
  'address',
  'zip',
  'city',
  'province',
  'nation',
  'telephone',
  'fax',
  'email',
  'pec',
] as const;

type TextField = Exclude<
  keyof CompanyData,
  'active' | 'assigned_users' | 'referrer' | 'legal_status' | 'type' | 'status' | 'priority'
>;

interface FieldDef {
  name: TextField;
  /** Translation key under companies.fields */
  label: string;
  maxlength: number;
  type?: 'text' | 'email' | 'url' | 'tel';
  /** Grid columns on wide screens (out of 6) */
  span?: 2 | 3 | 6;
  multiline?: boolean;
}

interface SectionDef {
  title: string;
  fields: FieldDef[];
}

/** Column sizes of the legacy `customer` table (backend CompanyWrite). */
const LEGAL_ADDRESS: FieldDef[] = [
  { name: 'address', label: 'address', maxlength: 5000, span: 6 },
  { name: 'zip', label: 'zip', maxlength: 5, span: 2 },
  { name: 'city', label: 'city', maxlength: 100, span: 2 },
  { name: 'province', label: 'province', maxlength: 50, span: 2 },
  { name: 'nation', label: 'nation', maxlength: 100, span: 2 },
  { name: 'telephone', label: 'telephone', maxlength: 20, type: 'tel', span: 2 },
  { name: 'fax', label: 'fax', maxlength: 20, type: 'tel', span: 2 },
  { name: 'email', label: 'email', maxlength: 255, type: 'email', span: 3 },
  { name: 'pec', label: 'pec', maxlength: 100, type: 'email', span: 3 },
];

const OPERATIONAL_ADDRESS: FieldDef[] = [
  { name: 'address_operational', label: 'address', maxlength: 250, span: 6 },
  { name: 'zip_operational', label: 'zip', maxlength: 10, span: 2 },
  { name: 'city_operational', label: 'city', maxlength: 100, span: 2 },
  { name: 'province_operational', label: 'province', maxlength: 100, span: 2 },
  { name: 'nation_operational', label: 'nation', maxlength: 100, span: 2 },
  { name: 'telephone_operational', label: 'telephone', maxlength: 50, type: 'tel', span: 2 },
  { name: 'fax_operational', label: 'fax', maxlength: 50, type: 'tel', span: 2 },
  { name: 'email_operational', label: 'email', maxlength: 100, type: 'email', span: 3 },
  { name: 'pec_operational', label: 'pec', maxlength: 100, type: 'email', span: 3 },
];

const SECTIONS: SectionDef[] = [
  {
    title: 'tax',
    fields: [
      { name: 'vat', label: 'vat', maxlength: 20, span: 2 },
      { name: 'cf', label: 'cf', maxlength: 20, span: 2 },
      { name: 'url', label: 'url', maxlength: 255, type: 'url', span: 2 },
      { name: 'employees', label: 'employees', maxlength: 255, span: 3 },
      { name: 'revenue', label: 'revenue', maxlength: 255, span: 3 },
    ],
  },
  {
    title: 'key_contact',
    fields: [
      { name: 'contact_title', label: 'contact_title', maxlength: 50, span: 2 },
      { name: 'contact_first_name', label: 'contact_first_name', maxlength: 255, span: 2 },
      { name: 'contact_last_name', label: 'contact_last_name', maxlength: 255, span: 2 },
      { name: 'contact_role', label: 'contact_role', maxlength: 100, span: 2 },
      { name: 'contact_email', label: 'email', maxlength: 255, type: 'email', span: 2 },
      { name: 'contact_phone', label: 'contact_phone', maxlength: 20, type: 'tel', span: 2 },
    ],
  },
];

/** FR-14 "Dati generali": create and edit a company. No mandatory field (FR-DATA-01b). */
@Component({
  selector: 'app-company-general',
  imports: [ReactiveFormsModule, NgTemplateOutlet, TranslatePipe, UserPicker],
  templateUrl: './company-general.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyGeneral {
  private readonly companies = inject(CompaniesService);
  private readonly router = inject(Router);
  protected readonly context = inject(CompanyContext);

  protected readonly knownStatuses = KNOWN_STATUSES;
  protected readonly legalAddress = LEGAL_ADDRESS;
  protected readonly operationalAddress = OPERATIONAL_ADDRESS;
  protected readonly sections = SECTIONS;
  protected readonly options = toSignal(
    this.companies.formOptions().pipe(catchError(() => of(null))),
    { initialValue: null },
  );
  protected readonly saving = signal(false);
  protected readonly saved = signal(false);
  protected readonly saveError = signal<SaveError | null>(null);
  protected readonly showOperational = signal(false);

  private readonly fb = inject(NonNullableFormBuilder);
  protected readonly form = this.fb.group({
    ...EMPTY_COMPANY,
    assigned_users: this.fb.control<string[]>([]),
    referrer: this.fb.control<number | null>(null),
  });

  constructor() {
    effect(() => {
      const company = this.context.company();
      const data: CompanyData = { ...EMPTY_COMPANY, ...(company ?? {}) };
      this.form.reset(data);
      this.showOperational.set(ADDRESS_FIELDS.some((field) => data[`${field}_operational`] !== ''));
      if (this.context.canEdit()) {
        this.form.enable();
      } else {
        this.form.disable();
      }
    });
  }

  protected control(name: TextField): FormControl<string> {
    return this.form.controls[name];
  }

  protected setAssigned(users: readonly string[]): void {
    const control = this.form.controls.assigned_users;
    control.setValue([...users]);
    control.markAsDirty();
  }

  protected copyLegalAddress(): void {
    const value = this.form.getRawValue();
    for (const field of ADDRESS_FIELDS) {
      this.form.controls[`${field}_operational`].setValue(value[field]);
    }
    this.form.markAsDirty();
  }

  protected save(): void {
    if (this.saving() || !this.context.canEdit()) {
      return;
    }
    const data: CompanyData = this.form.getRawValue();
    const current = this.context.company();
    this.saving.set(true);
    this.saved.set(false);
    this.saveError.set(null);
    const request = current ? this.companies.update(current.id, data) : this.companies.create(data);
    request.subscribe({
      next: (company) => {
        this.saving.set(false);
        this.saved.set(true);
        this.context.set(company);
        if (!current) {
          void this.router.navigate(['/companies', company.id, 'general']);
        }
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.saveError.set(toSaveError(err));
      },
    });
  }
}

function toSaveError(err: unknown): SaveError {
  if (!(err instanceof HttpErrorResponse)) {
    return 'generic';
  }
  if (err.status === 409) {
    const detail = (err.error as { detail?: { field?: string } } | null)?.detail;
    return detail?.field === 'vat' ? 'duplicate_vat' : 'duplicate_company';
  }
  if (err.status === 422) {
    return 'invalid';
  }
  return err.status === 403 ? 'forbidden' : 'generic';
}

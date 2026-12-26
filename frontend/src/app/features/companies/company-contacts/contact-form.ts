import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  OnInit,
  inject,
  input,
  linkedSignal,
  output,
  signal,
} from '@angular/core';
import { FormControl, NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';
import { Observable } from 'rxjs';

import { CompanyPicker } from '../../contacts/company-picker/company-picker';
import { ContactCompany } from '../../contacts/contact.model';
import { ContactsService } from '../../contacts/contacts.service';
import { CompaniesService } from '../companies.service';
import { CompanyContact, CompanyContactData, EMPTY_CONTACT } from '../company.model';

type TextField = Exclude<keyof CompanyContactData, 'opt_out'>;

interface FieldDef {
  name: TextField;
  label: string;
  maxlength: number;
  type?: 'text' | 'email' | 'tel' | 'url';
  wide?: boolean;
}

type FormError = 'invalid' | 'mobile' | 'company' | 'generic';

/** Column sizes of the legacy `contacts` table (backend CompanyContactWrite). */
const FIELDS: FieldDef[] = [
  { name: 'title', label: 'companies.fields.contact_title', maxlength: 50 },
  { name: 'first_name', label: 'companies.fields.contact_first_name', maxlength: 50 },
  { name: 'last_name', label: 'companies.fields.contact_last_name', maxlength: 100 },
  { name: 'role', label: 'companies.fields.contact_role', maxlength: 100 },
  { name: 'email', label: 'companies.fields.email', maxlength: 100, type: 'email' },
  { name: 'email2', label: 'companies.contacts.email2', maxlength: 100, type: 'email' },
  { name: 'phone', label: 'companies.fields.telephone', maxlength: 100, type: 'tel' },
  { name: 'mobile', label: 'companies.fields.contact_phone', maxlength: 50, type: 'tel' },
  { name: 'office_phone', label: 'companies.contacts.office_phone', maxlength: 75, type: 'tel' },
  { name: 'office_phone2', label: 'companies.contacts.office_phone2', maxlength: 59, type: 'tel' },
  { name: 'website', label: 'companies.fields.url', maxlength: 100, type: 'url', wide: true },
];

/** customer.contactPhone, which mirrors the key contact's mobile, holds 20 characters. */
const KEY_CONTACT_MOBILE_MAX = 20;

/**
 * FR-31: create or edit a contact in a modal. From the company page the company is fixed
 * (`companyId`); from the contacts page it is chosen in the form (`pickCompany`).
 */
@Component({
  selector: 'app-contact-form',
  imports: [ReactiveFormsModule, TranslatePipe, CompanyPicker],
  templateUrl: './contact-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ContactForm implements OnInit {
  private readonly companies = inject(CompaniesService);
  private readonly contacts = inject(ContactsService);

  /** Company of the contact, when it is fixed. */
  readonly companyId = input<number>();
  readonly pickCompany = input(false);
  /** With `pickCompany`: the current company of the contact. */
  readonly initialCompany = input<ContactCompany | null>(null);
  /** With `pickCompany`: the user cannot save a contact without company. */
  readonly companyRequired = input(false);
  /** The contact to edit; null creates a new one. */
  readonly contact = input<CompanyContact | null>(null);
  readonly saved = output<CompanyContact>();
  readonly closed = output<void>();

  protected readonly fields = FIELDS;
  protected readonly saving = signal(false);
  protected readonly error = signal<FormError | null>(null);
  protected readonly company = linkedSignal(() => this.initialCompany());
  protected readonly isKeyContact = computed(() => this.contact()?.key_contact ?? false);

  protected readonly form = inject(NonNullableFormBuilder).group({ ...EMPTY_CONTACT });

  ngOnInit(): void {
    this.form.reset({ ...EMPTY_CONTACT, ...(this.contact() ?? {}) });
  }

  protected control(name: TextField): FormControl<string> {
    return this.form.controls[name];
  }

  protected maxlength(def: FieldDef): number {
    return def.name === 'mobile' && this.isKeyContact() ? KEY_CONTACT_MOBILE_MAX : def.maxlength;
  }

  protected save(): void {
    if (this.saving()) {
      return;
    }
    if (this.pickCompany() && this.companyRequired() && !this.company()) {
      this.error.set('company');
      return;
    }
    this.saving.set(true);
    this.error.set(null);
    this.request().subscribe({
      next: (result) => {
        this.saving.set(false);
        this.saved.emit(result);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const code = (err as HttpErrorResponse).error?.detail?.code as string | undefined;
        if (code === 'key_contact_mobile_too_long') {
          this.error.set('mobile');
        } else if (code === 'company_required') {
          this.error.set('company');
        } else {
          this.error.set((err as HttpErrorResponse).status === 422 ? 'invalid' : 'generic');
        }
      },
    });
  }

  private request(): Observable<CompanyContact> {
    const data = this.form.getRawValue();
    const contact = this.contact();
    if (this.pickCompany()) {
      const body = { ...data, company_id: this.company()?.id ?? null };
      return contact ? this.contacts.update(contact.id, body) : this.contacts.create(body);
    }
    const companyId = this.companyId()!;
    return contact
      ? this.companies.updateContact(companyId, contact.id, data)
      : this.companies.createContact(companyId, data);
  }
}

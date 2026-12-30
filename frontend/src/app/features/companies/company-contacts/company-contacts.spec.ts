import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyContext } from '../company-detail/company-context';
import { Company, CompanyContact, EMPTY_COMPANY } from '../company.model';
import { CompanyContacts } from './company-contacts';

const COMPANY: Company = {
  ...EMPTY_COMPANY,
  id: 7,
  company: 'Acme srl',
  insert_datetime: null,
  last_update_datetime: null,
  counts: { contacts: 2, notes: 0, reminders: 0, proposals: 0, attachments: 0 },
  can_edit: true,
  can_delete: false,
};

const contact = (values: Partial<CompanyContact>): CompanyContact => ({
  id: 1,
  key_contact: false,
  title: '',
  first_name: '',
  last_name: '',
  role: '',
  email: '',
  phone: '',
  mobile: '',
  office_phone: '',
  office_phone2: '',
  email2: '',
  website: '',
  note: '',
  opt_out: false,
  reminder_count: 0,
  ...values,
});

describe('CompanyContacts', () => {
  let http: HttpTestingController;

  function render(company = COMPANY) {
    TestBed.configureTestingModule({
      imports: [CompanyContacts],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        CompanyContext,
      ],
    });
    http = TestBed.inject(HttpTestingController);
    TestBed.inject(CompanyContext).set(company);
    const fixture = TestBed.createComponent(CompanyContacts);
    fixture.detectChanges();
    return fixture;
  }

  afterEach(() => http.verify());

  it('FR-14: lists the contacts of the company, marking the key contact', async () => {
    const fixture = render();
    http.expectOne('/api/v1/companies/7/contacts').flush([
      contact({
        id: 1,
        key_contact: true,
        first_name: 'Mario',
        last_name: 'Rossi',
        mobile: '333',
      }),
      contact({ id: 2, first_name: 'Anna', last_name: 'Bianchi', office_phone: '051 1' }),
    ]);
    await fixture.whenStable();
    fixture.detectChanges();

    const rows = [...(fixture.nativeElement as HTMLElement).querySelectorAll('tbody tr')];
    expect(rows.length).toBe(2);
    expect(rows[0].textContent).toContain('Mario Rossi');
    expect(rows[0].textContent).toContain('companies.contacts.key_contact');
    expect(rows[1].textContent).toContain('051 1'); // office phone when there is no phone
  });

  it('FR-31: a new contact is added to the list and to the tab counter', async () => {
    const fixture = render();
    http.expectOne('/api/v1/companies/7/contacts').flush([contact({ id: 1, last_name: 'Rossi' })]);
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;

    [...el.querySelectorAll<HTMLButtonElement>('button')]
      .find((b) => b.textContent?.includes('companies.contacts.new'))!
      .click();
    fixture.detectChanges();
    expect(el.querySelector('app-contact-form')).not.toBeNull();

    el.querySelector<HTMLButtonElement>('app-contact-form button[type=submit]')!.click();
    http
      .expectOne({ method: 'POST', url: '/api/v1/companies/7/contacts' })
      .flush(contact({ id: 2, last_name: 'Verdi' }));
    fixture.detectChanges();

    expect(el.querySelectorAll('tbody tr').length).toBe(2);
    expect(el.querySelector('app-contact-form')).toBeNull();
    expect(TestBed.inject(CompanyContext).company()?.counts.contacts).toBe(3);
  });

  it('FR-31: deletes a contact after the confirmation; the key contact leaves the company', async () => {
    const fixture = render({ ...COMPANY, can_delete: true, contact_last_name: 'Rossi' });
    http
      .expectOne('/api/v1/companies/7/contacts')
      .flush([contact({ id: 1, key_contact: true, last_name: 'Rossi' }), contact({ id: 2 })]);
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const click = (css: string) => {
      el.querySelector<HTMLButtonElement>(css)!.click();
      fixture.detectChanges();
    };

    click('tbody tr .btn.text-error');
    expect(el.querySelector('app-contact-form')).toBeNull(); // the row click edits
    expect(el.querySelector('[role=alertdialog]')?.textContent).toContain(
      'contacts.delete_key_contact',
    );
    click('[role=alertdialog] .btn-ghost'); // cancelled: nothing is sent
    expect(el.querySelector('[role=alertdialog]')).toBeNull();

    click('tbody tr .btn.text-error');
    click('[role=alertdialog] .btn-error');
    http.expectOne({ method: 'DELETE', url: '/api/v1/contacts/1' }).flush(null);
    fixture.detectChanges();
    expect(el.querySelectorAll('tbody tr').length).toBe(1);
    const company = TestBed.inject(CompanyContext).company();
    expect(company?.counts.contacts).toBe(1);
    expect(company?.contact_last_name).toBe('');
  });

  it('AC-AUTH-03: without the right to delete there is no button', async () => {
    const fixture = render();
    http.expectOne('/api/v1/companies/7/contacts').flush([contact({ id: 1 })]);
    await fixture.whenStable();
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).querySelector('.btn.text-error')).toBeNull();
  });

  it('FR-14: says so when the company has no contacts', async () => {
    const fixture = render();
    http.expectOne('/api/v1/companies/7/contacts').flush([]);
    await fixture.whenStable();
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).textContent).toContain(
      'companies.contacts.empty',
    );
  });

  it('FR-32: downloads the vCard even without the right to edit or delete', async () => {
    const fixture = render({ ...COMPANY, can_edit: false, can_delete: false });
    http.expectOne('/api/v1/companies/7/contacts').flush([contact({ id: 3, last_name: 'Rossi' })]);
    await fixture.whenStable();
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const link = el.querySelector<HTMLAnchorElement>('tbody a[download]')!;
    expect(link.getAttribute('href')).toBe('/api/v1/contacts/3/vcard');
    el.addEventListener('click', (event) => event.preventDefault());
    link.click();
    fixture.detectChanges();
    expect(el.querySelector('app-contact-form')).toBeNull();
  });
});

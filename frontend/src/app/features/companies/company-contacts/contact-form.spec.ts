import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyContact, EMPTY_CONTACT } from '../company.model';
import { ContactForm } from './contact-form';

const KEY: CompanyContact = {
  ...EMPTY_CONTACT,
  id: 5,
  key_contact: true,
  first_name: 'Mario',
  last_name: 'Rossi',
  reminder_count: 0,
};

describe('ContactForm', () => {
  let http: HttpTestingController;

  function render(contact: CompanyContact | null) {
    TestBed.configureTestingModule({
      imports: [ContactForm],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideTranslateService()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(ContactForm);
    fixture.componentRef.setInput('companyId', 7);
    fixture.componentRef.setInput('contact', contact);
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const field = (fixture: { nativeElement: unknown }, placeholder: string) =>
    el(fixture).querySelector<HTMLInputElement>(`input[placeholder="${placeholder}"]`)!;

  afterEach(() => http.verify());

  it('FR-31: creates a contact of the company', () => {
    const fixture = render(null);
    const saved: CompanyContact[] = [];
    fixture.componentInstance.saved.subscribe((c) => saved.push(c));

    const first = field(fixture, 'companies.fields.contact_first_name');
    first.value = 'Giulia';
    first.dispatchEvent(new Event('input'));
    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();

    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies/7/contacts' });
    expect(req.request.body).toEqual({ ...EMPTY_CONTACT, first_name: 'Giulia' });
    req.flush({ ...KEY, id: 9, key_contact: false, first_name: 'Giulia' });
    expect(saved.map((c) => c.id)).toEqual([9]);
  });

  it('FR-31: edits an existing contact; FR-18 key contact mobile is limited to 20', () => {
    const fixture = render(KEY);
    expect(field(fixture, 'companies.fields.contact_first_name').value).toBe('Mario');
    expect(field(fixture, 'companies.fields.contact_phone').getAttribute('maxlength')).toBe('20');
    expect(el(fixture).textContent).toContain('companies.contacts.key_contact_hint');

    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    http
      .expectOne({ method: 'PUT', url: '/api/v1/companies/7/contacts/5' })
      .flush(
        { detail: { code: 'key_contact_mobile_too_long' } },
        { status: 422, statusText: 'Unprocessable' },
      );
    fixture.detectChanges();
    expect(el(fixture).textContent).toContain('companies.contacts.mobile_too_long');
  });

  it('closes without saving on cancel', () => {
    const fixture = render(null);
    let closed = false;
    fixture.componentInstance.closed.subscribe(() => (closed = true));
    el(fixture).querySelector<HTMLButtonElement>('.modal-action button[type=button]')!.click();
    expect(closed).toBe(true);
  });
});

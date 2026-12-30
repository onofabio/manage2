import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { Permission } from '../../../core/auth/user.model';
import { EMPTY_CONTACT } from '../../companies/company.model';
import { ContactListItem } from '../contact.model';
import { ContactList } from './contact-list';

const ITEM: ContactListItem = {
  ...EMPTY_CONTACT,
  id: 5,
  key_contact: false,
  first_name: 'Mario',
  last_name: 'Rossi',
  email: 'mario@acme.example',
  reminder_count: 2,
  company_id: 7,
  company: 'Acme srl',
  can_edit: true,
  can_delete: true,
};

describe('ContactList', () => {
  let http: HttpTestingController;
  let perms: number;

  beforeEach(() => {
    localStorage.clear();
    perms = Permission.ReadAll | Permission.EditAll;
    TestBed.configureTestingModule({
      imports: [ContactList],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        provideRouter([]),
        {
          provide: AuthService,
          useValue: { user: () => ({ username: 'anna', is_administrator: false, perms }) },
        },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const expectList = () => http.expectOne((req) => req.url === '/api/v1/contacts');

  async function render(items: ContactListItem[] = [ITEM], total = items.length) {
    const fixture = TestBed.createComponent(ContactList);
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/filters').flush({
      types: [],
      statuses: [],
      priorities: [],
      referrers: [],
      users: ['anna'],
      former_users: [],
    });
    const request = expectList();
    request.flush({ items, total, page: 1, page_size: 100 });
    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };
    await settle();
    const el = fixture.nativeElement as HTMLElement;
    const click = (selector: string) => {
      el.querySelector<HTMLElement>(selector)!.click();
      fixture.detectChanges();
    };
    return { fixture, el, click, settle, params: request.request.params };
  }

  const answer = (items: ContactListItem[], total = items.length) =>
    expectList().flush({ items, total, page: 1, page_size: 100 });

  it('FR-30: lists the contacts by last name, with a link to the company', async () => {
    const { el, params } = await render();
    expect([params.get('sort'), params.get('direction'), params.get('page')]).toEqual([
      'name',
      'asc',
      '1',
    ]);
    const row = el.querySelector('tbody tr')!;
    expect(row.textContent).toContain('Rossi Mario');
    expect(row.querySelector('a[href="/companies/7"]')?.textContent).toContain('Acme srl');
    expect(row.querySelector('a[href="mailto:mario@acme.example"]')).not.toBeNull();
  });

  it('NFR-12: role, phone and mobile share a cell with a related field', async () => {
    const { el } = await render([
      { ...ITEM, role: 'Acquisti', office_phone: '051 123456', mobile: '333 1234567' },
    ]);
    const cells = [...el.querySelectorAll('tbody td')];
    expect(cells.length).toBe(el.querySelectorAll('thead th').length);
    expect(cells[0].textContent).toContain('Acquisti');
    const numbers = [...cells[3].querySelectorAll('a')].map((a) => a.getAttribute('href'));
    expect(numbers).toEqual(['tel:051123456', 'tel:3331234567']);
  });

  it('FR-30: filters and sorting are sent and remembered per user', async () => {
    const { el, click, settle } = await render();
    click('button[aria-controls=contact-filters]');
    const select = el.querySelector<HTMLSelectElement>('select[formcontrolname=has_company]')!;
    select.value = 'false';
    select.dispatchEvent(new Event('change'));
    await settle();
    let req = expectList();
    expect(req.request.params.get('has_company')).toBe('false');
    req.flush({ items: [], total: 0, page: 1, page_size: 100 });
    await settle();
    expect(el.textContent).toContain('contacts.empty');

    [...el.querySelectorAll<HTMLButtonElement>('th button')]
      .find((button) => button.textContent?.includes('contacts.company'))!
      .click();
    await settle();
    req = expectList();
    expect(req.request.params.get('sort')).toBe('company');
    req.flush({ items: [], total: 0, page: 1, page_size: 100 });
    const saved = JSON.parse(localStorage.getItem('manage2.contacts.list.anna')!);
    expect([saved.has_company, saved.sort]).toEqual(['false', 'company']);
  });

  it('FR-31: creates a contact for a company found by name, then reloads', async () => {
    const { el, click, settle, fixture } = await render();
    click('header button');
    const search = el.querySelector<HTMLInputElement>('app-company-picker input')!;
    search.value = 'zet';
    search.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    await vi.waitFor(() =>
      http
        .expectOne((r) => r.url === '/api/v1/contacts/company-options')
        .flush([{ id: 9, company: 'Zeta spa' }]),
    );
    fixture.detectChanges();
    click('app-company-picker li button');
    expect(el.querySelector('[data-testid=contact-company]')?.textContent).toContain('Zeta spa');

    click('app-contact-form button[type=submit]');
    const req = http.expectOne({ method: 'POST', url: '/api/v1/contacts' });
    expect(req.request.body).toEqual({ ...EMPTY_CONTACT, company_id: 9 });
    req.flush({ ...ITEM, id: 6, last_name: 'Neri', first_name: '' });
    await settle();
    answer([ITEM]);
    await settle();
    expect(el.querySelector('app-contact-form')).toBeNull();
    expect(el.querySelector('[role=status]')?.textContent).toContain('contacts.created');
  });

  it('FR-31: a contact can lose its company, but not when it is the key contact', async () => {
    const key = { ...ITEM, id: 8, key_contact: true };
    const { el, click, settle } = await render([ITEM, key]);
    click('tbody tr:nth-child(2) button');
    expect(el.querySelector('app-company-picker button')).toBeNull();
    click('app-contact-form .modal-action button[type=button]');

    click('tbody tr:nth-child(1) button');
    click('app-company-picker button');
    click('app-contact-form button[type=submit]');
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/contacts/5' });
    expect(req.request.body.company_id).toBeNull();
    req.flush({ ...ITEM, company_id: null, company: '' });
    await settle();
    answer([ITEM]);
  });

  it('FR-AUTH-02: without full rights the company is mandatory', async () => {
    perms = 0;
    const { el, click } = await render();
    click('header button');
    click('app-contact-form button[type=submit]');
    expect(el.textContent).toContain('contacts.company_required');
  });

  it('FR-31: deletes only after the confirmation', async () => {
    const { el, click, settle } = await render([{ ...ITEM, key_contact: true }]);
    click('tbody button.text-error');
    expect(el.querySelector('app-contact-form')).toBeNull();
    const dialog = el.querySelector('[role=alertdialog]')!;
    expect(dialog.textContent).toContain('contacts.delete_key_contact');

    click('[role=alertdialog] .btn-error');
    http
      .expectOne({ method: 'DELETE', url: '/api/v1/contacts/5' })
      .flush(null, { status: 500, statusText: 'Error' });
    await settle();
    expect(dialog.textContent).toContain('contacts.delete_error');

    click('[role=alertdialog] .btn-error');
    http.expectOne({ method: 'DELETE', url: '/api/v1/contacts/5' }).flush(null);
    await settle();
    answer([]);
    await settle();
    expect(el.querySelector('[role=alertdialog]')).toBeNull();
    expect(el.textContent).toContain('contacts.empty');
  });

  it('goes back a page when the last row of the last page is deleted', async () => {
    const { click, settle } = await render([ITEM], 101);
    click('nav.join button:last-child');
    await settle();
    answer([ITEM], 101);
    await settle();
    click('tbody button.text-error');
    click('[role=alertdialog] .btn-error');
    http.expectOne({ method: 'DELETE', url: '/api/v1/contacts/5' }).flush(null);
    await settle();
    answer([], 100);
    await settle();
    const req = expectList();
    expect(req.request.params.get('page')).toBe('1');
    req.flush({ items: [ITEM], total: 100, page: 1, page_size: 100 });
  });

  it('FR-AUTH-02/03: actions follow the rights on each contact', async () => {
    const { el } = await render([
      { ...ITEM, can_delete: false },
      { ...ITEM, id: 6, can_edit: false, can_delete: false },
    ]);
    const [own, other] = [...el.querySelectorAll('tbody tr')];
    expect(own.querySelector('[data-icon=edit]')).not.toBeNull();
    expect(own.querySelector('[data-icon=trash]')).toBeNull();
    expect(other.querySelector('.cards-actions button')).toBeNull();
  });

  it('FR-32: every row downloads its vCard, without opening the form', async () => {
    const { el, fixture } = await render([
      ITEM,
      { ...ITEM, id: 6, can_edit: false, can_delete: false },
    ]);
    const links = [...el.querySelectorAll<HTMLAnchorElement>('tbody a[download]')];
    expect(links.map((a) => a.getAttribute('href'))).toEqual([
      '/api/v1/contacts/5/vcard',
      '/api/v1/contacts/6/vcard',
    ]);
    // jsdom cannot navigate: stop the download itself.
    el.addEventListener('click', (event) => event.preventDefault());
    links[0].click();
    fixture.detectChanges();
    expect(el.querySelector('app-contact-form')).toBeNull();
  });
});

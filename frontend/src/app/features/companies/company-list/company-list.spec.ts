import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { CompanyListItem, Page } from '../company.model';
import { CompanyList } from './company-list';

const ITEM: CompanyListItem = {
  id: 1,
  company: 'Acme srl',
  contact: 'Mario Rossi',
  city: 'Milano',
  province: 'MI',
  nation: 'Italia',
  status: 'Contacted',
  priority: 'Normal',
  type: 'customer',
  active: true,
  assigned_users: ['anna', 'luca'],
  insert_datetime: '2026-01-01T09:00:00',
  proposal_count: 2,
  reminder_count: 1,
  note_count: 3,
  can_edit: true,
};

const page = (total: number, items: CompanyListItem[] = [ITEM]): Page<CompanyListItem> => ({
  items,
  total,
  page: 1,
  page_size: 100,
});

describe('CompanyList', () => {
  let http: HttpTestingController;
  let perms = 0;

  beforeEach(() => {
    perms = 0;
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [CompanyList],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        provideRouter([]),
        { provide: AuthService, useValue: { user: () => ({ username: 'anna', perms }) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function render(formerUsers: string[] = []) {
    const fixture = TestBed.createComponent(CompanyList);
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/filters').flush({
      types: ['customer'],
      statuses: ['Contacted'],
      priorities: ['Normal'],
      referrers: [],
      users: ['anna'],
      former_users: formerUsers,
    });
    return fixture;
  }

  function expectList() {
    return http.expectOne((req) => req.url === '/api/v1/companies');
  }

  it('AC-21d: "Esporta" only with the export permission', () => {
    const button = () => {
      const fixture = render();
      expectList().flush(page(1));
      fixture.detectChanges();
      return [...(fixture.nativeElement as HTMLElement).querySelectorAll('button')].find((b) =>
        b.textContent?.includes('companies.export.open'),
      );
    };
    expect(button()).toBeUndefined();
    perms = 8;
    expect(button()).toBeDefined();
  });

  it('FR-10: loads the first page sorted by company name and shows the rows', async () => {
    const fixture = render();
    const req = expectList();
    expect(req.request.params.get('page')).toBe('1');
    expect(req.request.params.get('page_size')).toBe('100');
    expect(req.request.params.get('sort')).toBe('company');
    expect(req.request.params.get('direction')).toBe('asc');
    expect(req.request.params.has('search')).toBe(false);
    req.flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();

    const text = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(text).toContain('Acme srl');
    expect(text).toContain('Mario Rossi');
    expect(text).toContain('anna, luca');
    expect(text).toContain('01/01/2026');
  });

  it('FR-10: clicking a header sorts, clicking again reverses the order', async () => {
    const fixture = render();
    expectList().flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();

    const header = () =>
      (fixture.nativeElement as HTMLElement).querySelectorAll<HTMLButtonElement>('th button')[2];
    header().click();
    fixture.detectChanges();
    await fixture.whenStable();
    let req = expectList();
    expect(req.request.params.get('sort')).toBe('city');
    expect(req.request.params.get('direction')).toBe('asc');
    req.flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();

    header().click();
    fixture.detectChanges();
    await fixture.whenStable();
    req = expectList();
    expect(req.request.params.get('direction')).toBe('desc');
    req.flush(page(1));
  });

  it('FR-10: moves to the next page', async () => {
    const fixture = render();
    expectList().flush(page(250));
    await fixture.whenStable();
    fixture.detectChanges();

    const next = (fixture.nativeElement as HTMLElement).querySelector<HTMLButtonElement>(
      'nav.join button:last-child',
    );
    expect(next?.disabled).toBe(false);
    next?.click();
    fixture.detectChanges();
    await fixture.whenStable();
    const req = expectList();
    expect(req.request.params.get('page')).toBe('2');
    req.flush(page(250));
  });

  it('FR-12: filters and sorting are remembered per user', async () => {
    localStorage.setItem(
      'manage2.companies.list.anna',
      JSON.stringify({ status: 'Contacted', sort: 'city', direction: 'desc', page: 3 }),
    );
    const fixture = render();
    const req = expectList();
    expect(req.request.params.get('status')).toBe('Contacted');
    expect(req.request.params.get('sort')).toBe('city');
    expect(req.request.params.get('direction')).toBe('desc');
    expect(req.request.params.get('page')).toBe('1');
    req.flush(page(0, []));
    await fixture.whenStable();
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).textContent).toContain('companies.list.empty');
  });

  it('FR-12: the user filter lists active users, then removed users still assigned', async () => {
    const fixture = render(['ex.utente']);
    expectList().flush(page(0, []));
    await fixture.whenStable();
    fixture.detectChanges();
    (fixture.nativeElement as HTMLElement)
      .querySelector<HTMLButtonElement>('button[aria-controls=company-filters]')!
      .click();
    fixture.detectChanges();
    const select = (fixture.nativeElement as HTMLElement).querySelector<HTMLSelectElement>(
      'select[formcontrolname=assigned_user]',
    )!;
    const active = [...select.querySelectorAll(':scope > option')].map((o) =>
      o.textContent?.trim(),
    );
    expect(active).toEqual(['common.all', 'anna']);
    const group = select.querySelector('optgroup')!;
    expect(group.label).toBe('user_picker.removed_group');
    expect([...group.querySelectorAll('option')].map((o) => o.value)).toEqual(['ex.utente']);
  });

  it('FR-12: no removed-users group when there are none', async () => {
    const fixture = render();
    expectList().flush(page(0, []));
    await fixture.whenStable();
    fixture.detectChanges();
    const root = fixture.nativeElement as HTMLElement;
    root.querySelector<HTMLButtonElement>('button[aria-controls=company-filters]')!.click();
    fixture.detectChanges();
    expect(root.querySelector('select[formcontrolname=assigned_user]')).not.toBeNull();
    expect(root.querySelector('optgroup')).toBeNull();
  });

  it('FR-71: the note counter of an editable company creates a note from the list', async () => {
    const fixture = render();
    expectList().flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;

    const badge = el.querySelector<HTMLButtonElement>(
      'tbody button[title="companies.list.add_note"]',
    );
    expect(badge?.textContent).toContain('3');
    badge!.click();
    fixture.detectChanges();
    http.expectOne('/api/v1/notes/types').flush([{ id: 1, text: 'Free note' }]);
    fixture.detectChanges();
    const form = el.querySelector('app-note-form');
    expect(form?.textContent).toContain('Acme srl');

    const text = form!.querySelector<HTMLTextAreaElement>('textarea')!;
    text.value = 'Telefonata di follow-up';
    text.dispatchEvent(new Event('input'));
    form!.querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies/1/notes' });
    expect(req.request.body.text).toBe('Telefonata di follow-up');
    req.flush({
      id: 50,
      note_type: 1,
      note_type_text: 'Free note',
      text: 'Telefonata di follow-up',
      user: 'anna',
      note_datetime: '2026-12-21T09:00:00',
      insert_datetime: null,
      last_update_datetime: null,
    });
    fixture.detectChanges();

    expect(el.querySelector('app-note-form')).toBeNull();
    expect(
      el.querySelector('tbody button[title="companies.list.add_note"]')?.textContent,
    ).toContain('4');
  });

  it('FR-AUTH-02: a read-only company shows the note counter without the quick action', async () => {
    const fixture = render();
    expectList().flush(page(1, [{ ...ITEM, can_edit: false }]));
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('tbody button[title="companies.list.add_note"]')).toBeNull();
    expect(el.querySelector('tbody [title="companies.list.notes"]')?.textContent).toContain('3');
  });

  it('FR-71: the reminder counter of an editable company creates a reminder from the list', async () => {
    const fixture = render();
    expectList().flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;

    const badge = el.querySelector<HTMLButtonElement>(
      'tbody button[title="companies.list.add_reminder"]',
    );
    expect(badge?.textContent).toContain('1');
    badge!.click();
    fixture.detectChanges();
    http
      .expectOne('/api/v1/reminders/options')
      .flush({ types: [{ id: 1, text: 'Call' }], users: ['anna', 'luca'] });
    fixture.detectChanges();
    const form = el.querySelector('app-reminder-form');
    expect(form?.textContent).toContain('Acme srl');

    const text = form!.querySelector<HTMLTextAreaElement>('textarea')!;
    text.value = 'Richiamare';
    text.dispatchEvent(new Event('input'));
    form!.querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies/1/reminders' });
    expect(req.request.body.text).toBe('Richiamare');
    expect(req.request.body.users).toEqual(['anna']);
    req.flush({
      id: 60,
      reminder_type: 1,
      reminder_type_text: 'Call',
      text: 'Richiamare',
      due_datetime: '2026-12-22T09:00:00',
      alert: 0,
      users: ['anna'],
      creator_user: 'anna',
      closed: false,
      insert_datetime: null,
      last_update_datetime: null,
    });
    fixture.detectChanges();

    expect(el.querySelector('app-reminder-form')).toBeNull();
    expect(
      el.querySelector('tbody button[title="companies.list.add_reminder"]')?.textContent,
    ).toContain('2');
  });

  it('FR-AUTH-02: a read-only company shows the reminder counter without the quick action', async () => {
    const fixture = render();
    expectList().flush(page(1, [{ ...ITEM, can_edit: false }]));
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('tbody button[title="companies.list.add_reminder"]')).toBeNull();
    expect(el.querySelector('tbody [title="companies.list.reminders"]')?.textContent).toContain(
      '1',
    );
  });

  it('FR-71: the proposal counter of an editable company creates a proposal from the list', async () => {
    const fixture = render();
    expectList().flush(page(1, [{ ...ITEM, active: false }]));
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;

    const badge = el.querySelector<HTMLButtonElement>(
      'tbody button[title="companies.list.add_proposal"]',
    );
    const before = Number(badge?.textContent?.trim());
    badge!.click();
    fixture.detectChanges();
    http.expectOne('/api/v1/proposals/products').flush([]);
    fixture.detectChanges();
    const form = el.querySelector('app-proposal-form');
    expect(form?.textContent).toContain('Acme srl');

    const [description, amount] = [...form!.querySelectorAll<HTMLInputElement>('tbody input')];
    description.value = 'Consulenza';
    description.dispatchEvent(new Event('input'));
    amount.value = '500';
    amount.dispatchEvent(new Event('input'));
    form!.querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies/1/proposals' });
    expect(req.request.body.items).toEqual([
      { code: '', description: 'Consulenza', amount: '500.00', discount: '0.00' },
    ]);
    req.flush({
      id: 9,
      status: 'proposal',
      insert_date: '2026-12-21',
      order_date: null,
      invoice_date: null,
      description: '',
      payment_details: '',
      notes: '',
      invoice: '',
      invoice_name: '',
      items: [],
      amount: '500.00',
      discount: '0.00',
      total: '500.00',
    });
    fixture.detectChanges();

    expect(el.querySelector('app-proposal-form')).toBeNull();
    expect(
      Number(
        el.querySelector('tbody button[title="companies.list.add_proposal"]')?.textContent?.trim(),
      ),
    ).toBe(before + 1);
  });

  it('FR-AUTH-02: a read-only company shows the proposal counter without the quick action', async () => {
    const fixture = render();
    expectList().flush(page(1, [{ ...ITEM, can_edit: false }]));
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('tbody button[title="companies.list.add_proposal"]')).toBeNull();
    expect(el.querySelector('tbody [title="companies.list.proposals"]')).not.toBeNull();
  });

  it('shows representative icons on the counters', async () => {
    const fixture = render();
    expectList().flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();
    const icons = [
      ...(fixture.nativeElement as HTMLElement).querySelectorAll('tbody app-icon[data-icon]'),
    ].map((i) => i.getAttribute('data-icon'));
    expect(icons).toEqual(expect.arrayContaining(['proposal', 'note', 'reminder']));
  });

  it('NFR-12: the sort list of the card view changes the field and keeps the direction', async () => {
    const fixture = render();
    expectList().flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();
    const bar = (fixture.nativeElement as HTMLElement).querySelector('.cards-only')!;

    bar.querySelector('button')!.click();
    fixture.detectChanges();
    await fixture.whenStable();
    let req = expectList();
    expect(req.request.params.get('sort')).toBe('company');
    expect(req.request.params.get('direction')).toBe('desc');
    req.flush(page(1));
    await fixture.whenStable();
    fixture.detectChanges();

    const select = bar.querySelector('select')!;
    select.value = 'city';
    select.dispatchEvent(new Event('change'));
    fixture.detectChanges();
    await fixture.whenStable();
    req = expectList();
    expect(req.request.params.get('sort')).toBe('city');
    expect(req.request.params.get('direction')).toBe('desc');
    expect(req.request.params.get('page')).toBe('1');
    req.flush(page(1));
  });
});

import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { CompanyContext } from '../company-detail/company-context';
import { Company, CompanyReminder, EMPTY_COMPANY } from '../company.model';
import { CompanyReminders } from './company-reminders';

const COMPANY: Company = {
  ...EMPTY_COMPANY,
  id: 7,
  company: 'Acme srl',
  insert_datetime: null,
  last_update_datetime: null,
  counts: { contacts: 0, notes: 0, reminders: 2, proposals: 0, attachments: 0 },
  can_edit: true,
  can_delete: true,
};

const reminder = (values: Partial<CompanyReminder>): CompanyReminder => ({
  id: 1,
  reminder_type: 1,
  reminder_type_text: 'Call',
  text: '',
  due_datetime: '2099-05-01T15:30:00',
  alert: 15,
  users: ['luca'],
  creator_user: 'luca',
  closed: false,
  insert_datetime: null,
  last_update_datetime: null,
  ...values,
});

describe('CompanyReminders', () => {
  let http: HttpTestingController;

  async function render(company: Company, reminders: CompanyReminder[]) {
    TestBed.configureTestingModule({
      imports: [CompanyReminders],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        CompanyContext,
        { provide: AuthService, useValue: { user: () => ({ username: 'anna' }) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    TestBed.inject(CompanyContext).set(company);
    const fixture = TestBed.createComponent(CompanyReminders);
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/7/reminders').flush(reminders);
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const buttons = (fixture: { nativeElement: unknown }, label: string) =>
    [...el(fixture).querySelectorAll<HTMLButtonElement>('button')].filter(
      (b) => b.textContent?.includes(label) || b.getAttribute('aria-label') === label,
    );
  const count = () => TestBed.inject(CompanyContext).company()?.counts.reminders;

  afterEach(() => http.verify());

  it('FR-60: lists due date, notice, type, text, assignees and state; overdue in red', async () => {
    const fixture = await render(COMPANY, [
      reminder({ id: 2, text: 'Scaduto', due_datetime: '2020-01-01T09:00:00' }),
      reminder({ id: 1, text: 'Richiamare', users: ['anna', 'luca'] }),
      reminder({ id: 3, text: 'Fatto', closed: true }),
    ]);
    const rows = [...el(fixture).querySelectorAll('tbody tr')];
    expect(rows.length).toBe(3);
    expect(rows[0].textContent).toContain('01/01/2020 09:00');
    expect(rows[0].textContent).toContain('reminders.overdue');
    expect(rows[0].querySelector('.text-error')).not.toBeNull();
    expect(rows[1].textContent).toContain('reminders.types.Call');
    expect(rows[1].textContent).toContain('reminders.alerts.minutes_other');
    expect(rows[1].textContent).toContain('anna, luca');
    expect(rows[1].textContent).toContain('reminders.open');
    expect(rows[2].textContent).toContain('reminders.closed');
  });

  it('FR-60: a new reminder goes to the list and to the open counter', async () => {
    const fixture = await render(COMPANY, [reminder({ id: 1 })]);
    buttons(fixture, 'reminders.new')[0].click();
    fixture.detectChanges();
    http.expectOne('/api/v1/reminders/options').flush({ types: [], users: ['anna'] });
    fixture.detectChanges();

    const textarea = el(fixture).querySelector<HTMLTextAreaElement>('app-reminder-form textarea')!;
    textarea.value = 'Nuovo';
    textarea.dispatchEvent(new Event('input'));
    el(fixture).querySelector<HTMLButtonElement>('app-reminder-form button[type=submit]')!.click();
    http
      .expectOne({ method: 'POST', url: '/api/v1/companies/7/reminders' })
      .flush(reminder({ id: 4, text: 'Nuovo', due_datetime: '2098-01-01T09:00:00' }));
    fixture.detectChanges();

    const rows = [...el(fixture).querySelectorAll('tbody tr')];
    expect(rows.map((r) => r.textContent?.includes('Nuovo'))).toEqual([true, false]);
    expect(count()).toBe(3);
  });

  it('FR-64: closes and reopens a reminder, updating the open counter', async () => {
    const fixture = await render(COMPANY, [reminder({ id: 1, text: 'Da chiudere' })]);
    buttons(fixture, 'reminders.close')[0].click();
    const close = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/reminders/1/state' });
    expect(close.request.body).toEqual({ closed: true });
    close.flush(reminder({ id: 1, text: 'Da chiudere', closed: true }));
    fixture.detectChanges();
    expect(el(fixture).querySelector('tbody tr')?.textContent).toContain('reminders.closed');
    expect(count()).toBe(1);

    buttons(fixture, 'reminders.reopen')[0].click();
    const reopen = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/reminders/1/state' });
    expect(reopen.request.body).toEqual({ closed: false });
    reopen.flush(reminder({ id: 1, text: 'Da chiudere' }));
    fixture.detectChanges();
    expect(count()).toBe(2);
  });

  it('FR-AUTH-03: deletes a reminder after confirmation', async () => {
    const fixture = await render(COMPANY, [reminder({ id: 1, text: 'Da eliminare' })]);
    buttons(fixture, 'reminders.delete')[0].click();
    fixture.detectChanges();
    expect(el(fixture).querySelector('[role=alertdialog]')).not.toBeNull();

    el(fixture).querySelector<HTMLButtonElement>('[role=alertdialog] .btn-error')!.click();
    http.expectOne({ method: 'DELETE', url: '/api/v1/companies/7/reminders/1' }).flush(null);
    fixture.detectChanges();

    expect(el(fixture).querySelector('[role=alertdialog]')).toBeNull();
    expect(el(fixture).textContent).toContain('reminders.empty');
    expect(count()).toBe(1);
  });

  it('FR-AUTH-02/03: hides the actions the user cannot do', async () => {
    const readOnly = await render({ ...COMPANY, can_edit: false, can_delete: false }, [
      reminder({}),
    ]);
    expect(buttons(readOnly, 'reminders.new')).toEqual([]);
    expect(buttons(readOnly, 'reminders.close')).toEqual([]);
    expect(buttons(readOnly, 'reminders.edit')).toEqual([]);
    TestBed.resetTestingModule();

    const noDelete = await render({ ...COMPANY, can_delete: false }, [reminder({})]);
    expect(buttons(noDelete, 'reminders.edit').length).toBe(1);
    expect(buttons(noDelete, 'reminders.delete')).toEqual([]);
  });

  it('FR-62: every row downloads the calendar file, also without edit rights', async () => {
    const fixture = await render({ ...COMPANY, can_edit: false, can_delete: false }, [
      reminder({ id: 9 }),
    ]);

    const link = el(fixture).querySelector<HTMLAnchorElement>('a[download]')!;
    expect(link.getAttribute('href')).toBe('/api/v1/companies/7/reminders/9/ics');
    expect(link.getAttribute('aria-label')).toBe('reminders.ics');
  });

  it('FR-62/NFR-16: the confirmation mentions the cancellation only for upcoming ones', async () => {
    const fixture = await render(COMPANY, [
      reminder({ id: 2, due_datetime: '2020-01-01T09:00:00' }),
      reminder({ id: 1, due_datetime: '2099-01-01T09:00:00' }),
    ]);
    const mentions = (index: number) => {
      buttons(fixture, 'reminders.delete')[index].click();
      fixture.detectChanges();
      const dialog = el(fixture).querySelector('[role=alertdialog]')!;
      const found = dialog.textContent!.includes('reminders.delete_invite');
      dialog.querySelector<HTMLButtonElement>('.btn-ghost')!.click();
      fixture.detectChanges();
      return found;
    };

    // Listed as the API sorts them: soonest first, so the past one comes first.
    expect([mentions(0), mentions(1)]).toEqual([false, true]);
  });
});

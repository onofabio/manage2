import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { CompanyReminder } from '../company.model';
import {
  addUser,
  addableUsers,
  assignedChips,
  removeUser,
} from '../../../shared/user-picker/testing';
import { ReminderForm } from './reminder-form';

const OPTIONS = {
  types: [
    { id: 1, text: 'Call' },
    { id: 2, text: 'Meeting' },
    { id: 9, text: 'Fiera' },
  ],
  users: ['anna', 'luca', 'marco'],
};

const REMINDER: CompanyReminder = {
  id: 5,
  reminder_type: 2,
  reminder_type_text: 'Meeting',
  text: 'Incontro in sede',
  due_datetime: '2026-05-01T15:30:00',
  alert: 90,
  users: ['luca', 'ex_utente'],
  creator_user: 'luca',
  closed: false,
  insert_datetime: null,
  last_update_datetime: null,
};

describe('ReminderForm', () => {
  let http: HttpTestingController;

  function render(reminder: CompanyReminder | null) {
    TestBed.configureTestingModule({
      imports: [ReminderForm],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        { provide: AuthService, useValue: { user: () => ({ username: 'anna' }) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(ReminderForm);
    fixture.componentRef.setInput('companyId', 7);
    fixture.componentRef.setInput('reminder', reminder);
    fixture.detectChanges();
    http.expectOne('/api/v1/reminders/options').flush(OPTIONS);
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const submit = (fixture: { nativeElement: unknown }) =>
    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();

  afterEach(() => http.verify());

  it('FR-60: a new reminder is due tomorrow at 9:00, assigned to me, and needs a text', () => {
    const fixture = render(null);
    const due = el(fixture).querySelector<HTMLInputElement>('input[type=datetime-local]')!;
    expect(due.value).toMatch(/^\d{4}-\d{2}-\d{2}T09:00$/);
    expect(assignedChips(el(fixture))).toEqual(['anna']);
    expect(addableUsers(el(fixture))).toEqual(['luca', 'marco']);

    submit(fixture);
    fixture.detectChanges();
    http.expectNone({ method: 'POST' });
    expect(el(fixture).textContent).toContain('reminders.text_required');

    const text = el(fixture).querySelector<HTMLTextAreaElement>('textarea')!;
    text.value = 'Richiamare';
    text.dispatchEvent(new Event('input'));
    addUser(el(fixture), 'marco');
    submit(fixture);
    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies/7/reminders' });
    expect(req.request.body).toEqual({
      reminder_type: 1,
      text: 'Richiamare',
      due_datetime: due.value,
      alert: 0,
      users: ['anna', 'marco'],
    });
    req.flush({ ...REMINDER, id: 6 });
  });

  it('FR-60: needs at least one assigned user', () => {
    const fixture = render(null);
    const text = el(fixture).querySelector<HTMLTextAreaElement>('textarea')!;
    text.value = 'Richiamare';
    text.dispatchEvent(new Event('input'));
    removeUser(el(fixture), 'anna');
    submit(fixture);
    fixture.detectChanges();
    http.expectNone({ method: 'POST' });
    expect(el(fixture).textContent).toContain('reminders.users_required');
  });

  it('FR-60: removed users alone are not enough', () => {
    const fixture = render({ ...REMINDER, users: ['ex_utente', 'luca'] });
    removeUser(el(fixture), 'luca');
    fixture.detectChanges();
    expect(assignedChips(el(fixture))).toEqual(['ex_utente (removed)']);
    submit(fixture);
    fixture.detectChanges();
    http.expectNone({ method: 'PUT' });
    expect(el(fixture).textContent).toContain('reminders.users_required');
  });

  it('FR-60: edits a reminder; keeps unknown types, notices and former users', () => {
    const fixture = render(REMINDER);
    const selects = el(fixture).querySelectorAll('select');
    const alertOptions = [...selects[0].querySelectorAll('option')];
    expect(alertOptions.length).toBe(16);
    expect(
      alertOptions.some((o) => o.textContent?.includes('reminders.alerts.minutes_other')),
    ).toBe(true);
    const types = [...selects[1].querySelectorAll('option')].map((o) => o.textContent?.trim());
    expect(types).toEqual(['reminders.types.Call', 'reminders.types.Meeting', 'Fiera']);
    expect(assignedChips(el(fixture))).toEqual(['luca', 'ex_utente (removed)']);
    expect(el(fixture).querySelector<HTMLTextAreaElement>('textarea')!.value).toBe(
      'Incontro in sede',
    );

    submit(fixture);
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/reminders/5' });
    expect(req.request.body).toEqual({
      reminder_type: 2,
      text: 'Incontro in sede',
      due_datetime: '2026-05-01T15:30',
      alert: 90,
      users: ['luca', 'ex_utente'],
    });
    req.flush(REMINDER);
  });

  it('shows the API validation error by code', () => {
    const fixture = render(REMINDER);
    submit(fixture);
    http
      .expectOne({ method: 'PUT', url: '/api/v1/companies/7/reminders/5' })
      .flush({ detail: { code: 'invalid_users' } }, { status: 422, statusText: 'Unprocessable' });
    fixture.detectChanges();
    expect(el(fixture).textContent).toContain('reminders.errors.invalid_users');
  });
});

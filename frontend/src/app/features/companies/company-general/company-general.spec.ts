import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyContext } from '../company-detail/company-context';
import { Company, EMPTY_COMPANY } from '../company.model';
import {
  addUser,
  addableUsers,
  assignedChips,
  removeUser,
} from '../../../shared/user-picker/testing';
import { CompanyGeneral } from './company-general';

const OPTIONS = {
  types: ['customer', 'other'],
  statuses: ['Contacted'],
  priorities: ['High', 'Normal'],
  legal_statuses: ['Srl'],
  referrers: [{ id: 3, value: 'Fiera' }],
  users: ['anna', 'luca'],
};

const COMPANY: Company = {
  ...EMPTY_COMPANY,
  id: 7,
  company: 'Acme srl',
  city: 'Bologna',
  assigned_users: ['anna'],
  insert_datetime: '2026-01-01T09:00:00',
  last_update_datetime: null,
  counts: { contacts: 1, notes: 0, reminders: 0, proposals: 2, attachments: 0 },
  can_edit: true,
  can_delete: false,
};

describe('CompanyGeneral', () => {
  let http: HttpTestingController;
  let context: CompanyContext;

  function render(company: Company | null) {
    TestBed.configureTestingModule({
      imports: [CompanyGeneral],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        provideRouter([]),
        CompanyContext,
      ],
    });
    http = TestBed.inject(HttpTestingController);
    context = TestBed.inject(CompanyContext);
    context.set(company);
    const fixture = TestBed.createComponent(CompanyGeneral);
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/form-options').flush(OPTIONS);
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const input = (fixture: { nativeElement: unknown }, name: string) =>
    el(fixture).querySelector<HTMLInputElement>(`[formcontrolname="${name}"], input[maxlength]`)!;

  afterEach(() => http.verify());

  it('FR-14: creates a company with every field empty and opens its page', async () => {
    const fixture = render(null);
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);

    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies' });
    expect(req.request.body).toEqual(EMPTY_COMPANY);
    req.flush({ ...COMPANY, company: '' });
    await fixture.whenStable();

    expect(navigate).toHaveBeenCalledWith(['/companies', 7, 'general']);
    expect(context.company()?.id).toBe(7);
  });

  it('FR-14, AC-DATA-07: edits a company; FR-17 adds and removes assigned users', async () => {
    const fixture = render({ ...COMPANY, assigned_users: ['anna', 'vecchio.utente'] });
    const name = input(fixture, 'company');
    expect(name.value).toBe('Acme srl');
    name.value = 'Acme spa';
    name.dispatchEvent(new Event('input'));

    // Only the assigned users are shown; a removed user stays visible.
    expect(assignedChips(el(fixture))).toEqual(['anna', 'vecchio.utente (removed)']);
    expect(addableUsers(el(fixture))).toEqual(['luca']);
    addUser(el(fixture), 'luca');
    fixture.detectChanges();
    removeUser(el(fixture), 'anna');
    fixture.detectChanges();
    expect(assignedChips(el(fixture))).toEqual(['vecchio.utente (removed)', 'luca']);
    expect(addableUsers(el(fixture))).toEqual(['anna']);

    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7' });
    expect(req.request.body.company).toBe('Acme spa');
    expect(req.request.body.assigned_users).toEqual(['vecchio.utente', 'luca']);
    req.flush({ ...COMPANY, company: 'Acme spa' });
    await fixture.whenStable();
    fixture.detectChanges();
    expect(el(fixture).textContent).toContain('companies.form.saved');
  });

  it('FR-DATA-01: shows the duplicate message returned by the API', async () => {
    const fixture = render(COMPANY);
    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    http
      .expectOne({ method: 'PUT', url: '/api/v1/companies/7' })
      .flush(
        { detail: { code: 'company_exists', field: 'vat' } },
        { status: 409, statusText: 'Conflict' },
      );
    await fixture.whenStable();
    fixture.detectChanges();
    expect(el(fixture).textContent).toContain('companies.form.duplicate_vat');
  });

  it('FR-AUTH-02: without edit rights the form is read only', () => {
    const fixture = render({ ...COMPANY, can_edit: false });
    expect(input(fixture, 'company').disabled).toBe(true);
    expect(el(fixture).querySelector('button[type=submit]')).toBeNull();
    expect(assignedChips(el(fixture))).toEqual(['anna']);
    expect(el(fixture).querySelector('app-user-picker select')).toBeNull();
  });
});

import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { provideTranslateService } from '@ngx-translate/core';

import { Company, EMPTY_COMPANY } from '../company.model';
import { CompanyDetail } from './company-detail';

const COMPANY: Company = {
  ...EMPTY_COMPANY,
  id: 7,
  company: 'Acme srl',
  insert_datetime: null,
  last_update_datetime: null,
  counts: { contacts: 1, notes: 4, reminders: 0, proposals: 2, attachments: 0 },
  can_edit: true,
  can_delete: false,
};

describe('CompanyDetail', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [CompanyDetail],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        provideRouter([]),
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const tabs = (el: HTMLElement) => [...el.querySelectorAll('[role=tab]')];

  it('FR-14: shows the company name and one tab per section with its counter', async () => {
    const fixture = TestBed.createComponent(CompanyDetail);
    fixture.componentRef.setInput('id', '7');
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/7').flush(COMPANY);
    await fixture.whenStable();
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('h1')?.textContent).toContain('Acme srl');
    const labels = tabs(el).map((tab) => tab.textContent?.replace(/\s+/g, ' ').trim());
    expect(labels).toEqual([
      'companies.tabs.general',
      'companies.tabs.contacts 1',
      'companies.tabs.notes 4',
      'companies.tabs.reminders 0',
      'companies.tabs.proposals 2',
      'companies.tabs.attachments 0',
    ]);
    expect(tabs(el)[1].getAttribute('href')).toBe('/companies/7/contacts');
  });

  it('FR-14: a new company has only the general tab enabled', () => {
    const fixture = TestBed.createComponent(CompanyDetail);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('h1')?.textContent).toContain('companies.detail.new');
    const disabled = tabs(el).filter((tab) => tab.getAttribute('aria-disabled') === 'true');
    expect(disabled.length).toBe(5);
  });

  async function open(company: Company) {
    const fixture = TestBed.createComponent(CompanyDetail);
    fixture.componentRef.setInput('id', '7');
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/7').flush(company);
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const click = (css: string) => {
      el.querySelector<HTMLButtonElement>(css)!.click();
      fixture.detectChanges();
    };
    return { fixture, el, click };
  }

  const SUMMARY = {
    contacts: 1,
    proposals: 2,
    orders_and_invoices: 1,
    notes: 5,
    reminders: 3,
    attachments: 0,
  };

  it('AC-19: deletes the company only after a confirmation that says what goes with it', async () => {
    const { fixture, el, click } = await open({ ...COMPANY, can_delete: true });
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);

    click('header .btn-error');
    const confirm = () => el.querySelector<HTMLButtonElement>('[role=alertdialog] .btn-error')!;
    expect(confirm().disabled).toBe(true); // not before the user can see what is deleted
    http.expectOne('/api/v1/companies/7/deletion-summary').flush(SUMMARY);
    fixture.detectChanges();
    expect([...el.querySelectorAll('[role=alertdialog] li')].map((li) => li.textContent)).toEqual([
      'companies.tabs.contacts1',
      'companies.tabs.notes5',
      'companies.tabs.reminders3',
      'companies.tabs.proposals2',
      'companies.tabs.attachments0',
    ]);
    expect(el.textContent).toContain('companies.delete.orders_warning');

    // Cancelled: nothing is sent (http.verify).
    click('[role=alertdialog] .btn-ghost');
    expect(el.querySelector('[role=alertdialog]')).toBeNull();

    click('header .btn-error');
    http.expectOne('/api/v1/companies/7/deletion-summary').flush(SUMMARY);
    fixture.detectChanges();
    click('[role=alertdialog] .btn-error');
    http
      .expectOne({ method: 'DELETE', url: '/api/v1/companies/7' })
      .flush(null, { status: 500, statusText: 'Error' });
    fixture.detectChanges();
    expect(el.textContent).toContain('companies.delete.error_delete');
    expect(navigate).not.toHaveBeenCalled();

    click('[role=alertdialog] .btn-error');
    http.expectOne({ method: 'DELETE', url: '/api/v1/companies/7' }).flush(null);
    expect(navigate).toHaveBeenCalledWith(['/companies'], {
      state: { deletedCompany: 'Acme srl' },
    });
  });

  it('AC-AUTH-03: without the right to delete there is no button', async () => {
    const { el } = await open(COMPANY);
    expect(el.querySelector('header .btn-error')).toBeNull();
  });

  it('FR-AUTH-01: a missing or hidden company shows a not found message', async () => {
    const fixture = TestBed.createComponent(CompanyDetail);
    fixture.componentRef.setInput('id', '99');
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/99').flush(null, { status: 404, statusText: 'Not Found' });
    await fixture.whenStable();
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).textContent).toContain(
      'companies.detail.not_found',
    );
  });
});

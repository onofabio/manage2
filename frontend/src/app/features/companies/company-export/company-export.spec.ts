import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { CompanyListQuery, DEFAULT_QUERY } from '../company.model';
import { CompanyExport } from './company-export';
import { ALL_FIELDS, DEFAULT_FIELDS } from './export-fields';

const URL_EXPORT = '/api/v1/companies/export';

describe('CompanyExport', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [CompanyExport],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        { provide: AuthService, useValue: { user: () => ({ username: 'anna' }) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    vi.restoreAllMocks();
  });

  function render(query: Partial<CompanyListQuery> = {}) {
    const fixture = TestBed.createComponent(CompanyExport);
    fixture.componentRef.setInput('query', { ...DEFAULT_QUERY, ...query });
    fixture.componentRef.setInput('total', 250);
    const closed = vi.fn();
    fixture.componentInstance.closed.subscribe(closed);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const box = (field: string) => el.querySelector<HTMLInputElement>(`[data-field=${field}]`)!;
    const checked = () => ALL_FIELDS.filter((field) => box(field).checked);
    const click = (text: string) => {
      [...el.querySelectorAll<HTMLButtonElement>('button')]
        .find((b) => b.textContent?.trim() === text)!
        .click();
      fixture.detectChanges();
    };
    const toggle = (field: string) => {
      box(field).click();
      fixture.detectChanges();
    };
    return { fixture, el, box, checked, click, toggle, closed };
  }

  it('AC-21b: starts with the fields of the list and Excel', () => {
    const { checked, el } = render();
    expect(checked().sort()).toEqual([...DEFAULT_FIELDS].sort());
    expect(el.querySelector<HTMLInputElement>('input[value=xlsx]')!.checked).toBe(true);
  });

  it('AC-21b: selects all, goes back to the defaults and remembers the choice', () => {
    const first = render();
    first.click('companies.export.select_all');
    expect(first.checked().length).toBe(ALL_FIELDS.length);
    first.click('companies.export.defaults');
    first.toggle('vat');
    first.toggle('city');
    first.el.querySelector<HTMLInputElement>('input[value=csv]')!.click();
    first.fixture.destroy();

    const again = render();
    expect(again.checked()).toContain('vat');
    expect(again.checked()).not.toContain('city');
    expect(again.el.querySelector<HTMLInputElement>('input[value=csv]')!.checked).toBe(true);
  });

  it('AC-21b: email or mobile of the contact bring the opt-out', () => {
    const { box, toggle } = render();
    expect(box('contact_opt_out').checked).toBe(false);
    toggle('contact_email');
    expect(box('contact_opt_out').checked).toBe(true);
    expect(box('contact_opt_out').disabled).toBe(true);
    toggle('contact_email');
    expect(box('contact_opt_out').checked).toBe(false);
  });

  it('FR-21: without fields there is nothing to download', () => {
    const { el, toggle } = render();
    DEFAULT_FIELDS.forEach(toggle);
    const download = [...el.querySelectorAll<HTMLButtonElement>('button')].find(
      (b) => b.textContent?.trim() === 'companies.export.download',
    )!;
    expect(download.disabled).toBe(true);
  });

  it('AC-21: sends the filters without pages, saves the file and closes', () => {
    const create = vi.fn(() => 'blob:x');
    URL.createObjectURL = create;
    URL.revokeObjectURL = vi.fn();
    let name = '';
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
      this: HTMLAnchorElement,
    ) {
      name = this.download;
    });
    const { click, closed } = render({ page: 3, search: ' rossi ', type: 'lead' });

    click('companies.export.download');

    const request = http.expectOne({ method: 'POST', url: URL_EXPORT });
    expect(request.request.body).toEqual({
      sort: 'company',
      direction: 'asc',
      search: 'rossi',
      type: 'lead',
      format: 'xlsx',
      fields: ALL_FIELDS.filter((field) => DEFAULT_FIELDS.includes(field)),
    });
    request.flush(new Blob(['x']), {
      headers: { 'Content-Disposition': 'attachment; filename="aziende-2027-01-01.xlsx"' },
    });
    expect(name).toBe('aziende-2027-01-01.xlsx');
    expect(closed).toHaveBeenCalled();
  });

  it('FR-21: an error stays in the dialog', () => {
    const { el, click, closed, fixture } = render();
    click('companies.export.download');
    http.expectOne(URL_EXPORT).flush(new Blob(), { status: 403, statusText: 'Forbidden' });
    fixture.detectChanges();
    expect(el.querySelector('[role=alert]')!.textContent).toContain('companies.export.forbidden');
    expect(closed).not.toHaveBeenCalled();
  });
});

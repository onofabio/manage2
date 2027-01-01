import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyContext } from '../company-detail/company-context';
import { Company, CompanyAttachment, EMPTY_COMPANY } from '../company.model';
import { CompanyAttachments, MAX_BYTES, formatSize } from './company-attachments';

const URL = '/api/v1/companies/7/attachments';

const COMPANY: Company = {
  ...EMPTY_COMPANY,
  id: 7,
  company: 'Acme srl',
  insert_datetime: null,
  last_update_datetime: null,
  counts: { contacts: 0, notes: 0, reminders: 0, proposals: 0, attachments: 1 },
  can_edit: true,
  can_delete: true,
};

const attachment = (values: Partial<CompanyAttachment>): CompanyAttachment => ({
  id: 1,
  name: 'offerta.pdf',
  size: 2048,
  available: true,
  uploaded_by: 'anna',
  insert_datetime: '2026-05-01T15:30:00',
  ...values,
});

describe('CompanyAttachments', () => {
  let http: HttpTestingController;

  async function render(company: Company, attachments: CompanyAttachment[]) {
    TestBed.configureTestingModule({
      imports: [CompanyAttachments],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        CompanyContext,
      ],
    });
    http = TestBed.inject(HttpTestingController);
    TestBed.inject(CompanyContext).set(company);
    const fixture = TestBed.createComponent(CompanyAttachments);
    fixture.detectChanges();
    http.expectOne(URL).flush(attachments);
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const button = (label: string) =>
      [...el.querySelectorAll<HTMLButtonElement>('button')].find(
        (b) => b.textContent?.includes(label) || b.getAttribute('aria-label') === label,
      );
    const choose = (...files: File[]) => {
      const input = el.querySelector<HTMLInputElement>('input[type=file]')!;
      Object.defineProperty(input, 'files', { value: files, configurable: true });
      input.dispatchEvent(new Event('change'));
      fixture.detectChanges();
    };
    const counter = () => TestBed.inject(CompanyContext).company()!.counts.attachments;
    return { fixture, el, button, choose, counter };
  }

  afterEach(() => http.verify());

  it('FR-80: lists name, size, date and author, with the download link', async () => {
    const { el } = await render(COMPANY, [attachment({})]);
    const row = el.querySelector('tbody tr')!;
    expect(row.textContent).toContain('offerta.pdf');
    expect(row.textContent).toContain('2 KB');
    expect(row.textContent).toContain('01/05/2026 15:30');
    expect(row.textContent).toContain('anna');
    expect(row.querySelector('a')!.getAttribute('href')).toBe(`${URL}/1/file`);
  });

  it('FR-80: a missing file has no download link', async () => {
    const { el } = await render(COMPANY, [attachment({ size: null, available: false })]);
    expect(el.querySelector('tbody a')).toBeNull();
    expect(el.textContent).toContain('attachments.unavailable');
  });

  it('AC-80: without edit rights there is no upload, without delete rights no bin', async () => {
    const { el, button } = await render({ ...COMPANY, can_edit: false, can_delete: false }, [
      attachment({}),
    ]);
    expect(el.querySelector('input[type=file]')).toBeNull();
    expect(button('attachments.upload')).toBeUndefined();
    expect(button('attachments.delete')).toBeUndefined();
    expect(el.querySelector('tbody a')).not.toBeNull();
  });

  it('AC-80: sends the files one at a time and names the refused ones', async () => {
    const { fixture, el, choose, counter } = await render(COMPANY, []);
    const big = new File(['x'], 'grande.pdf');
    Object.defineProperty(big, 'size', { value: MAX_BYTES + 1 });
    choose(
      new File(['a'], 'virus.exe'),
      big,
      new File(['b'], 'proxy.pdf'),
      new File(['c'], 'ok.pdf'),
    );

    const first = http.expectOne({ method: 'POST', url: URL });
    expect((first.request.body as FormData).get('file')).toBeInstanceOf(File);
    first.flush(
      { detail: { code: 'type_not_allowed' } },
      { status: 422, statusText: 'Unprocessable' },
    );
    http.expectOne(URL).flush('', { status: 413, statusText: 'Too large' });
    http.expectOne(URL).flush(attachment({ id: 5, name: 'ok.pdf' }));
    fixture.detectChanges();

    const alert = el.querySelector('[role=alert]')!.textContent!;
    expect(alert).toContain('virus.exe: attachments.errors.type_not_allowed');
    expect(alert).toContain('grande.pdf: attachments.errors.file_too_big');
    expect(alert).toContain('proxy.pdf: attachments.errors.file_too_big');
    expect(el.querySelectorAll('tbody tr').length).toBe(1);
    expect(counter()).toBe(2);
  });

  it('NFR-16: cancelling the confirmation sends nothing', async () => {
    const { fixture, el, button, counter } = await render(COMPANY, [attachment({})]);
    button('attachments.delete')!.click();
    fixture.detectChanges();
    expect(el.querySelector('app-delete-dialog')!.textContent).toContain(
      'attachments.delete_confirm',
    );
    button('common.cancel')!.click();
    fixture.detectChanges();
    http.expectNone(`${URL}/1`);
    expect(el.querySelector('app-delete-dialog')).toBeNull();
    expect(counter()).toBe(1);
  });

  it('AC-80b: after the confirmation the row and the counter go', async () => {
    const { fixture, el, button, counter } = await render(COMPANY, [attachment({})]);
    button('attachments.delete')!.click();
    fixture.detectChanges();
    [...el.querySelectorAll<HTMLButtonElement>('app-delete-dialog button')]
      .find((b) => b.textContent?.includes('attachments.delete'))!
      .click();
    http.expectOne({ method: 'DELETE', url: `${URL}/1` }).flush(null);
    fixture.detectChanges();
    expect(el.querySelectorAll('tbody tr').length).toBe(0);
    expect(counter()).toBe(0);
  });

  it('FR-80: readable sizes', () => {
    expect([formatSize(12), formatSize(2048), formatSize(1.5 * 1024 * 1024)]).toEqual([
      '12 B',
      '2 KB',
      '1,5 MB',
    ]);
  });
});

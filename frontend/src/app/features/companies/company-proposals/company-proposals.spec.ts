import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyContext } from '../company-detail/company-context';
import { Company, CompanyProposal, EMPTY_COMPANY } from '../company.model';
import { CompanyProposals } from './company-proposals';
import { PROPOSAL } from './proposal-form.spec';

const COMPANY: Company = {
  ...EMPTY_COMPANY,
  id: 7,
  company: 'Acme srl',
  insert_datetime: null,
  last_update_datetime: null,
  counts: { contacts: 0, notes: 0, reminders: 0, proposals: 3, attachments: 0 },
  can_edit: true,
  can_delete: true,
};

const proposal = (values: Partial<CompanyProposal>): CompanyProposal => ({
  ...PROPOSAL,
  ...values,
});

const LIST = [
  proposal({ id: 3, status: 'invoice', invoice_date: '2026-06-10', invoice: '', total: '100.00' }),
  proposal({ id: 2, status: 'order', order_date: '2026-06-01', total: '200.50' }),
  proposal({ id: 1, total: '950.50' }),
];

describe('CompanyProposals', () => {
  let http: HttpTestingController;

  async function render(company: Company, proposals: CompanyProposal[]) {
    TestBed.configureTestingModule({
      imports: [CompanyProposals],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        CompanyContext,
      ],
    });
    http = TestBed.inject(HttpTestingController);
    TestBed.inject(CompanyContext).set(company);
    const fixture = TestBed.createComponent(CompanyProposals);
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/7/proposals').flush(proposals);
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const rows = (fixture: { nativeElement: unknown }) => [
    ...el(fixture).querySelectorAll<HTMLTableRowElement>('tbody tr'),
  ];
  const button = (root: Element, label: string) =>
    [...root.querySelectorAll<HTMLButtonElement>('button')].find(
      (b) => b.textContent?.includes(label) || b.getAttribute('aria-label') === label,
    );
  const count = () => TestBed.inject(CompanyContext).company()?.counts.proposals;
  const text = (node: Element | null | undefined) => node?.textContent?.replace(/\s+/g, ' ');

  afterEach(() => http.verify());

  it('FR-40: lists status, dates and totals; FR-42 warns about a missing invoice number', async () => {
    const fixture = await render(COMPANY, LIST);
    const [invoice, order, open] = rows(fixture);
    expect(text(invoice)).toContain('proposals.status.invoice');
    expect(text(invoice)).toContain('10/06/2026');
    expect(invoice.querySelector('[data-warning]')?.textContent).toContain(
      'proposals.invoice_missing',
    );
    expect(text(order)).toContain('proposals.status.order');
    expect(text(order)).toContain('01/06/2026');
    expect(text(open)).toContain('proposals.status.proposal');
    expect(text(open)).toContain('950,50 €');
    expect(text(el(fixture).querySelector('[data-total="grand"]'))?.trim()).toBe('1.251,00 €');

    // FR-40: every proposal has its PDF, in a new tab.
    const pdf = open.querySelector<HTMLAnchorElement>('a[aria-label="proposals.pdf"]')!;
    expect(pdf.getAttribute('href')).toBe('/api/v1/companies/7/proposals/1/pdf?lang=it');
    expect(pdf.target).toBe('_blank');
    // Only a proposal still open is edited; the others are viewed.
    expect(button(open, 'proposals.edit')).toBeDefined();
    expect(button(order, 'proposals.view')).toBeDefined();
    // FR-41: the next step of each status.
    expect(button(open, 'proposals.to_order')).toBeDefined();
    expect(button(order, 'proposals.to_invoice')).toBeDefined();
    expect(button(invoice, 'proposals.to_order')).toBeUndefined();
    expect(button(invoice, 'proposals.to_invoice')).toBeUndefined();
  });

  it('AC-41: turning a proposal into an order asks for confirmation', async () => {
    const fixture = await render(COMPANY, LIST);
    button(rows(fixture)[2], 'proposals.to_order')!.click();
    fixture.detectChanges();
    const dialog = el(fixture).querySelector('[role=alertdialog]')!;
    expect(dialog.textContent).toContain('proposals.status_confirm_order');
    http.expectNone({ method: 'PUT' });

    button(dialog, 'proposals.confirm')!.click();
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/proposals/1/status' });
    expect(req.request.body).toEqual({ status: 'order' });
    req.flush(proposal({ id: 1, status: 'order', order_date: '2026-12-21', total: '950.50' }));
    fixture.detectChanges();
    expect(el(fixture).querySelector('[role=alertdialog]')).toBeNull();
    expect(text(rows(fixture)[2])).toContain('proposals.status.order');
    expect(button(rows(fixture)[2], 'proposals.view')).toBeDefined();
  });

  it('FR-42: invoicing an order can set the invoice number', async () => {
    const fixture = await render(COMPANY, LIST);
    button(rows(fixture)[1], 'proposals.to_invoice')!.click();
    fixture.detectChanges();
    const dialog = el(fixture).querySelector('[role=alertdialog]')!;
    const input = dialog.querySelector<HTMLInputElement>('input')!;
    input.value = ' 7/2026 ';
    input.dispatchEvent(new Event('input'));
    button(dialog, 'proposals.confirm')!.click();
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/proposals/2/status' });
    expect(req.request.body).toEqual({ status: 'invoice', invoice: '7/2026' });
    req.flush(proposal({ id: 2, status: 'invoice', invoice: '7/2026' }));
    fixture.detectChanges();
    expect(text(rows(fixture)[1])).toContain('proposals.invoice_short');
  });

  it('AC-42: the invoice number of an invoice is set later', async () => {
    const fixture = await render(COMPANY, LIST);
    button(rows(fixture)[0], 'proposals.set_invoice')!.click();
    fixture.detectChanges();
    const dialog = el(fixture).querySelector('[role=dialog]')!;
    const input = dialog.querySelector<HTMLInputElement>('input')!;
    input.value = '8/2026';
    input.dispatchEvent(new Event('input'));
    dialog.querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/proposals/3/invoice' });
    expect(req.request.body).toEqual({ invoice: '8/2026' });
    req.flush(proposal({ id: 3, status: 'invoice', invoice: '8/2026' }));
    fixture.detectChanges();
    expect(rows(fixture)[0].querySelector('[data-warning]')).toBeNull();
  });

  it('FR-40: a new proposal goes to the top of the list and to the counter', async () => {
    const fixture = await render(COMPANY, LIST);
    button(el(fixture), 'proposals.new')!.click();
    fixture.detectChanges();
    http.expectOne('/api/v1/proposals/products').flush([]);
    fixture.detectChanges();
    const form = el(fixture).querySelector('app-proposal-form')!;
    const [description, amount] = [...form.querySelectorAll<HTMLInputElement>('tbody input')];
    description.value = 'Consulenza';
    description.dispatchEvent(new Event('input'));
    amount.value = '500';
    amount.dispatchEvent(new Event('input'));
    form.querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    http
      .expectOne({ method: 'POST', url: '/api/v1/companies/7/proposals' })
      .flush(proposal({ id: 4, total: '500.00' }));
    fixture.detectChanges();
    expect(el(fixture).querySelector('app-proposal-form')).toBeNull();
    expect(rows(fixture)[0].textContent).toContain('4');
    expect(count()).toBe(4);
  });

  it('FR-AUTH-03: delete after confirmation, in any status', async () => {
    const fixture = await render(COMPANY, LIST);
    button(rows(fixture)[0], 'proposals.delete')!.click();
    fixture.detectChanges();
    const dialog = el(fixture).querySelector('[role=alertdialog]')!;
    expect(dialog.textContent).toContain('proposals.delete_warning');
    button(dialog, 'proposals.delete')!.click();
    http.expectOne({ method: 'DELETE', url: '/api/v1/companies/7/proposals/3' }).flush(null);
    fixture.detectChanges();
    expect(rows(fixture).length).toBe(2);
    expect(count()).toBe(2);
  });

  it('FR-AUTH-02/03: a read-only company only shows the proposals', async () => {
    const fixture = await render({ ...COMPANY, can_edit: false, can_delete: false }, LIST);
    expect(button(el(fixture), 'proposals.new')).toBeUndefined();
    for (const row of rows(fixture)) {
      expect(button(row, 'proposals.view')).toBeDefined();
      expect(button(row, 'proposals.edit')).toBeUndefined();
      expect(button(row, 'proposals.to_order')).toBeUndefined();
      expect(button(row, 'proposals.to_invoice')).toBeUndefined();
      expect(button(row, 'proposals.set_invoice')).toBeUndefined();
      expect(button(row, 'proposals.delete')).toBeUndefined();
    }
  });
});

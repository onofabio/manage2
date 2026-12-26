import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyProposal } from '../company.model';
import { ProposalForm } from './proposal-form';

const PRODUCTS = [
  { id: 1, code: 'ATT', description: 'UNA TANTUM - ACTIVATION' },
  { id: 2, code: 'OOT - DOM', description: 'SERVIZIO DI DOMICILIAZIONE' },
];

export const PROPOSAL: CompanyProposal = {
  id: 12,
  status: 'proposal',
  insert_date: '2026-05-01',
  order_date: null,
  invoice_date: null,
  description: 'Servizi 2027',
  payment_details: 'Bonifico',
  notes: '',
  invoice: '',
  invoice_name: '',
  items: [
    { code: 'ATT', description: 'Attivazione', amount: '1000.00', discount: '100.00' },
    { code: 'VECCHIO', description: 'Codice fuori catalogo', amount: '50.50', discount: '0.00' },
  ],
  amount: '1050.50',
  discount: '100.00',
  total: '950.50',
};

describe('ProposalForm', () => {
  let http: HttpTestingController;

  function render(proposal: CompanyProposal | null, readonly = false) {
    TestBed.configureTestingModule({
      imports: [ProposalForm],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideTranslateService()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(ProposalForm);
    fixture.componentRef.setInput('companyId', 7);
    fixture.componentRef.setInput('proposal', proposal);
    fixture.componentRef.setInput('readonly', readonly);
    fixture.detectChanges();
    http.expectOne('/api/v1/proposals/products').flush(PRODUCTS);
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const rows = (fixture: { nativeElement: unknown }) => [
    ...el(fixture).querySelectorAll<HTMLTableRowElement>('tbody tr'),
  ];
  const type = (input: HTMLInputElement | HTMLTextAreaElement, value: string) => {
    input.value = value;
    input.dispatchEvent(new Event('input'));
  };
  const total = (fixture: { nativeElement: unknown }, name: string) =>
    el(fixture).querySelector(`[data-total="${name}"]`)?.textContent?.replace(/\s/g, ' ').trim();

  afterEach(() => http.verify());

  it('FR-40: a new proposal needs a described item with an amount', () => {
    const fixture = render(null);
    expect(el(fixture).querySelector('a[target=_blank]')).toBeNull();
    expect(rows(fixture).length).toBe(1);
    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    fixture.detectChanges();
    http.expectNone({ method: 'POST' });
    expect(el(fixture).textContent).toContain('proposals.item_description_required');
    expect(el(fixture).textContent).toContain('proposals.amount_invalid');
  });

  it('FR-40: choosing a code fills an empty description; totals follow the items', () => {
    const fixture = render(null);
    const [select] = [...rows(fixture)[0].querySelectorAll('select')];
    select.value = 'OOT - DOM';
    select.dispatchEvent(new Event('change'));
    fixture.detectChanges();
    const inputs = () => [...rows(fixture).at(-1)!.querySelectorAll<HTMLInputElement>('input')];
    expect(inputs()[0].value).toBe('SERVIZIO DI DOMICILIAZIONE');
    type(inputs()[1], '1200,5');
    type(inputs()[2], '200');

    [...el(fixture).querySelectorAll<HTMLButtonElement>('button')]
      .find((b) => b.textContent?.includes('proposals.add_item'))!
      .click();
    fixture.detectChanges();
    type(inputs()[0], 'Sala riunioni');
    type(inputs()[1], '99.99');
    fixture.detectChanges();
    expect(total(fixture, 'amount')).toBe('1.300,49 €');
    expect(total(fixture, 'discount')).toBe('200,00 €');
    expect(total(fixture, 'total')).toBe('1.100,49 €');

    type(el(fixture).querySelector('textarea')!, 'Servizi');
    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies/7/proposals' });
    expect(req.request.body).toEqual({
      description: 'Servizi',
      payment_details: '',
      notes: '',
      items: [
        {
          code: 'OOT - DOM',
          description: 'SERVIZIO DI DOMICILIAZIONE',
          amount: '1200.50',
          discount: '200.00',
        },
        { code: '', description: 'Sala riunioni', amount: '99.99', discount: '0.00' },
      ],
    });
    req.flush({ ...PROPOSAL, id: 13 });
  });

  it('FR-40: the discount cannot exceed the amount', () => {
    const fixture = render(null);
    const inputs = [...rows(fixture)[0].querySelectorAll<HTMLInputElement>('input')];
    type(inputs[0], 'Riga');
    type(inputs[1], '10');
    type(inputs[2], '11');
    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    fixture.detectChanges();
    http.expectNone({ method: 'POST' });
    expect(el(fixture).textContent).toContain('proposals.discount_exceeds');
  });

  it('FR-40: editing keeps a saved code that is no longer in the catalogue', () => {
    const fixture = render(PROPOSAL);
    const selects = rows(fixture).map((r) => r.querySelector('select')!);
    expect(selects.map((s) => s.value)).toEqual(['ATT', 'VECCHIO']);
    expect(total(fixture, 'total')).toBe('950,50 €');

    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/proposals/12' });
    expect(req.request.body.items[1]).toEqual({
      code: 'VECCHIO',
      description: 'Codice fuori catalogo',
      amount: '50.50',
      discount: '0.00',
    });
    req.flush({ detail: { code: 'proposal_locked' } }, { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();
    expect(el(fixture).textContent).toContain('proposals.errors.proposal_locked');
  });

  it('FR-41: an ordered proposal is read-only', () => {
    const fixture = render({ ...PROPOSAL, status: 'order', order_date: '2026-06-01' });
    expect(el(fixture).querySelector('button[type=submit]')).toBeNull();
    expect(el(fixture).textContent).toContain('proposals.locked');
    expect(el(fixture).textContent).toContain('01/06/2026');
    const fields = [...el(fixture).querySelectorAll<HTMLInputElement>('input, textarea, select')];
    expect(fields.every((f) => f.disabled)).toBe(true);
    expect(el(fixture).textContent).not.toContain('proposals.add_item');
    // FR-43: the PDF in either language.
    const links = [...el(fixture).querySelectorAll<HTMLAnchorElement>('a[target=_blank]')];
    expect(links.map((a) => a.getAttribute('href'))).toEqual([
      '/api/v1/companies/7/proposals/12/pdf?lang=it',
      '/api/v1/companies/7/proposals/12/pdf?lang=en',
    ]);
  });

  it('FR-AUTH-02: without edit rights the proposal is only shown', () => {
    const fixture = render(PROPOSAL, true);
    expect(el(fixture).querySelector('button[type=submit]')).toBeNull();
    expect(el(fixture).textContent).not.toContain('proposals.locked');
  });
});

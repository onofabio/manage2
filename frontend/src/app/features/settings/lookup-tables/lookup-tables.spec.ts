import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { LookupItem } from '../settings.model';
import { LookupTables } from './lookup-tables';

const URL = '/api/v1/settings/tables';
const item = (id: number, name: string, usage = 0): LookupItem => ({
  id,
  name,
  description: '',
  usage,
  can_delete: usage === 0,
});

describe('LookupTables', () => {
  let http: HttpTestingController;

  afterEach(() => http.verify());

  function render(items = [item(1, 'SRL', 3), item(2, 'SAPA')]) {
    TestBed.configureTestingModule({
      imports: [LookupTables],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideTranslateService()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(LookupTables);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const answer = (path: string, result: LookupItem[]) => {
      http.expectOne(`${URL}/${path}`).flush(result);
      fixture.detectChanges();
    };
    const click = (target: string | HTMLElement) => {
      (typeof target === 'string' ? el.querySelector<HTMLElement>(target)! : target).click();
      fixture.detectChanges();
    };
    const tab = (index: number) => click(el.querySelectorAll<HTMLElement>('[aria-pressed]')[index]);
    const type = (value: string) => {
      const field = el.querySelector<HTMLInputElement>('app-lookup-form [name=name]')!;
      field.value = value;
      field.dispatchEvent(new Event('input'));
      fixture.detectChanges();
    };
    answer('legal-statuses', items);
    return { fixture, el, click, answer, tab, type };
  }

  it('AC-98: a value in use has no trash', () => {
    const { el } = render();
    const [used, free] = [...el.querySelectorAll('tbody tr')];
    expect(used.querySelector('[data-icon=trash]')).toBeNull();
    expect(free.querySelector('[data-icon=trash]')).not.toBeNull();
    expect(used.children.length).toBe(el.querySelectorAll('thead th').length);
  });

  it('NFR-16: deletes only after the confirmation', () => {
    const { el, click, answer } = render();
    click('[data-icon=trash]');
    click('app-delete-dialog .modal-action .btn-ghost');
    expect(el.querySelector('app-delete-dialog')).toBeNull();
    http.expectNone(`${URL}/legal-statuses/2`);
    click('[data-icon=trash]');
    click('app-delete-dialog .btn-error');
    http.expectOne({ method: 'DELETE', url: `${URL}/legal-statuses/2` }).flush(null);
    answer('legal-statuses', [item(1, 'SRL', 3)]);
    expect(el.querySelector('[role=status]')?.textContent).toContain('settings.tables.deleted');
  });

  it('AC-98: creates, and shows a duplicate name under the field', () => {
    const { fixture, el, click, answer, type } = render();
    click('.btn-primary [data-icon=plus]');
    click('app-lookup-form button[type=submit]');
    expect(el.querySelector('app-lookup-form [role=alert]')?.textContent).toContain(
      'name_required',
    );
    type('Srl');
    click('app-lookup-form button[type=submit]');
    http
      .expectOne({ method: 'POST', url: `${URL}/legal-statuses` })
      .flush(
        { detail: { code: 'name_exists', field: 'name' } },
        { status: 409, statusText: 'Conflict' },
      );
    fixture.detectChanges();
    expect(el.querySelector('app-lookup-form [role=alert]')?.textContent).toContain('name_exists');
    type('Onlus');
    click('app-lookup-form button[type=submit]');
    const req = http.expectOne({ method: 'POST', url: `${URL}/legal-statuses` });
    expect(req.request.body).toEqual({ name: 'Onlus', description: '' });
    req.flush(item(3, 'Onlus'));
    answer('legal-statuses', []);
    expect(el.querySelector('app-lookup-form')).toBeNull();
  });

  it('AC-98: original types are translated but edited as they are; products have a description', () => {
    const { el, click, answer, tab } = render();
    tab(2);
    answer('note-types', [item(1, 'Call', 5), item(7, 'Fiera')]);
    const [call, fair] = [...el.querySelectorAll('tbody tr')];
    expect(call.textContent).toContain('notes.types.Call');
    expect(call.textContent).toContain('(Call)');
    expect(fair.textContent).not.toContain('(Fiera)');
    click(call as HTMLElement);
    expect(el.querySelector<HTMLInputElement>('[name=name]')!.value).toBe('Call');
    expect(el.querySelector('app-lookup-form')!.textContent).toContain('translated_hint');
    click('app-lookup-form .btn-ghost');

    tab(4);
    answer('products', [{ ...item(1, 'DOM', 2), can_delete: true }]);
    expect(el.querySelectorAll('thead th').length).toBe(4);
    click('[data-icon=trash]');
    expect(el.querySelector('app-delete-dialog')?.textContent).toContain('products.delete_used');
  });
});

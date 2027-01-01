import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Type } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from '../../core/auth/auth.service';
import { EmailSettings } from './email-settings/email-settings';
import { GeneralSettingsForm } from './general-settings/general-settings';
import { LayoutSettingsForm } from './layout-settings/layout-settings';
import { MessageSettingsForm } from './message-settings/message-settings';
import { SETTINGS } from './settings.testing';

const URL = '/api/v1/settings';

describe('Settings forms', () => {
  let http: HttpTestingController;
  const setMenuLabels = vi.fn();

  beforeEach(() => {
    setMenuLabels.mockClear();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        { provide: AuthService, useValue: { setMenuLabels } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  async function render<T>(component: Type<T>, inputs: Record<string, unknown> = {}) {
    const fixture = TestBed.createComponent(component);
    for (const [name, value] of Object.entries(inputs)) {
      fixture.componentRef.setInput(name, value);
    }
    fixture.detectChanges();
    http.expectOne(URL).flush(SETTINGS);
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const type = (selector: string, value: string, root = el) => {
      const field = root.querySelector<HTMLInputElement>(selector)!;
      field.value = value;
      field.dispatchEvent(new Event('input', { bubbles: true }));
      fixture.detectChanges();
    };
    const click = (selector: string, root = el) => {
      root.querySelector<HTMLElement>(selector)!.click();
      fixture.detectChanges();
    };
    return { fixture, el, type, click };
  }

  it('AC-96: saves the general settings and renames the menu at once', async () => {
    const { fixture, el, type, click } = await render(GeneralSettingsForm);
    type('[name=companies]', 'Clienti');
    type('[name=report_recipients]', 'a@example.com, c@example.com\n\n');
    expect(el.textContent).not.toContain('nav.proposals');
    click('input[type=checkbox]');
    click('button[type=submit]');
    const req = http.expectOne(`${URL}/general`);
    const menu_labels = { companies: 'Clienti', contacts: '', proposals: '' };
    expect(req.request.body).toEqual({
      only_admin_can_delete: false,
      menu_labels,
      report_recipients: ['a@example.com', 'c@example.com'],
    });
    req.flush(req.request.body);
    fixture.detectChanges();
    expect(setMenuLabels).toHaveBeenCalledWith(menu_labels);
    expect(el.querySelector('[role=status]')?.textContent).toContain('settings.saved');
  });

  it('AC-90: an empty password is not sent as a change, removing it is explicit', async () => {
    const { fixture, el, type, click } = await render(EmailSettings);
    const [mail, pec] = [...el.querySelectorAll('form')];
    expect(mail.textContent).toContain('settings.server.password_keep');
    expect(pec.textContent).toContain('settings.server.password_none');
    expect(pec.querySelector('[formcontrolname=remove_password]')).toBeNull();

    click('button[type=submit]', mail);
    let req = http.expectOne(`${URL}/mail`);
    expect(req.request.body).toEqual({
      host: 'localhost',
      port: 25,
      username: '',
      ssl: false,
      password: null,
    });
    req.flush(SETTINGS.mail);
    fixture.detectChanges();

    click('[formcontrolname=remove_password]', mail);
    click('button[type=submit]', mail);
    req = http.expectOne(`${URL}/mail`);
    expect(req.request.body.password).toBe('');
    req.flush({ ...SETTINGS.mail, has_password: false });

    type('[name=password]', 'nuova', pec);
    click('button[type=submit]', pec);
    req = http.expectOne(`${URL}/pec`);
    expect(req.request.body.password).toBe('nuova');
    expect(req.request.body.from_email).toBe('pec@example.com');
    req.flush(
      { detail: { code: 'invalid_host', field: 'host' } },
      { status: 422, statusText: 'Unprocessable' },
    );
    fixture.detectChanges();
    expect(pec.querySelector('[role=alert]')?.textContent).toContain('invalid_host');
    expect(pec.querySelector('[name=host]')?.getAttribute('aria-invalid')).toBe('true');
  });

  it('FR-96b: explains who sends the daily report to these addresses', async () => {
    const { el } = await render(GeneralSettingsForm);

    const hint = el.querySelector('#report-hint');
    expect(hint?.textContent?.trim()).toBe('settings.report_hint');
  });

  it('FR-90: a wrong port is reported without calling the API', async () => {
    const { el, type, click } = await render(EmailSettings);
    const mail = el.querySelector('form')!;
    type('[name=port]', '99999', mail);
    click('button[type=submit]', mail);
    expect(mail.querySelector('[role=alert]')?.textContent).toContain('invalid_port');
  });

  it('AC-92: a text nobody touched is sent back exactly as it was', async () => {
    const { fixture, el, click } = await render(MessageSettingsForm, { kind: 'proposals' });
    const [italian, english] = [...el.querySelectorAll<HTMLElement>('[contenteditable]')];
    expect(italian.textContent).toContain('Buongiorno');
    english.innerHTML = '<p>Good morning</p>';
    english.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    click('button[type=submit]');
    const { body } = http.expectOne(`${URL}/proposals`).request;
    expect(body.body_it).toBe(SETTINGS.proposals.body_it);
    expect(body.body_en).toBe('<p>Good morning</p>');
    expect(body.mode).toBe('FROM_FILE');
  });

  it('FR-93: invoices have no document mode', async () => {
    const { el, click } = await render(MessageSettingsForm, { kind: 'invoices' });
    expect(el.querySelector('select')).toBeNull();
    click('button[type=submit]');
    expect(http.expectOne(`${URL}/invoices`).request.body).not.toHaveProperty('mode');
  });

  it('AC-94: colours, footer and default colours', async () => {
    const { el, type, click } = await render(LayoutSettingsForm);
    type('[name=footer_bg]', '#112233');
    type('[name=footer_text]', 'Nuovo testo');
    click('button[type=submit]');
    const req = http.expectOne(`${URL}/layout`);
    expect(req.request.body).toEqual({
      colours: { ...SETTINGS.layout.colours, footer_bg: '#112233' },
      footer_text: 'Nuovo testo',
    });
    req.flush(SETTINGS.layout);
    click('fieldset button.w-fit');
    expect(el.querySelector<HTMLInputElement>('[name=header1_bg]')!.value).toBe('#1f52a0');
  });

  it('NFR-16: the logo is deleted only after the confirmation', async () => {
    const { fixture, el, click } = await render(LayoutSettingsForm);
    click('[data-icon=trash]');
    click('app-delete-dialog .modal-action .btn-ghost');
    expect(el.querySelector('app-delete-dialog')).toBeNull();
    http.expectNone(`${URL}/layout/logo`);
    click('[data-icon=trash]');
    click('app-delete-dialog .btn-error');
    const req = http.expectOne(`${URL}/layout/logo`);
    expect(req.request.method).toBe('DELETE');
    req.flush({ ...SETTINGS.layout, has_logo: false, own_logo: false });
    fixture.detectChanges();
    expect(el.querySelector('app-delete-dialog')).toBeNull();
    expect(el.querySelector('img')).toBeNull();
    expect(el.querySelector('[data-icon=trash]')).toBeNull();
  });
});

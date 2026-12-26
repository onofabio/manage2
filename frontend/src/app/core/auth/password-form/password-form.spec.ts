import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { PasswordForm } from './password-form';

describe('PasswordForm', () => {
  function render() {
    TestBed.configureTestingModule({
      imports: [PasswordForm],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideTranslateService()],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(PasswordForm);
    let changed = 0;
    fixture.componentInstance.changed.subscribe(() => changed++);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const submit = (current: string, password: string, password2: string) => {
      for (const [name, value] of Object.entries({ current, password, password2 })) {
        const input = el.querySelector<HTMLInputElement>(`#own-${name}`)!;
        input.value = value;
        input.dispatchEvent(new Event('input'));
      }
      el.querySelector<HTMLButtonElement>('button[type=submit]')!.click();
      fixture.detectChanges();
      return el.querySelector('[role=alert]')?.textContent?.trim();
    };
    return { http, fixture, el, submit, changed: () => changed };
  }

  const NEW = 'una nuova password';

  it('FR-05: nothing is sent until the form is valid', () => {
    const { http, submit } = render();
    expect(submit('', NEW, NEW)).toBe('password.errors.wrong_current_password');
    expect(submit('vecchia', 'corta', 'corta')).toBe('password.errors.password_too_short');
    expect(submit('vecchia', NEW, NEW + '!')).toBe('password.errors.password_mismatch');
    http.verify();
  });

  it('FR-05: shows a wrong current password under its field, then changes it', () => {
    const { http, fixture, el, submit, changed } = render();
    submit('sbagliata', NEW, NEW);
    http
      .expectOne({ method: 'PUT', url: '/api/v1/auth/password' })
      .flush(
        { detail: { code: 'wrong_current_password' } },
        { status: 422, statusText: 'Unprocessable' },
      );
    fixture.detectChanges();
    expect(el.querySelector('#current-error')).not.toBeNull();
    expect(changed()).toBe(0);

    submit('vecchia', NEW, NEW);
    const req = http.expectOne('/api/v1/auth/password');
    expect(req.request.body).toEqual({ current_password: 'vecchia', new_password: NEW });
    req.flush(null);
    expect(changed()).toBe(1);
  });
});

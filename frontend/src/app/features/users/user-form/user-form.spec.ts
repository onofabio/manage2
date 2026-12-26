import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { Permission } from '../../../core/auth/user.model';
import { UserListItem } from '../user-admin.model';
import { UserForm } from './user-form';

const LUCA: UserListItem = {
  id: 5,
  username: 'luca',
  email: 'luca@example.com',
  is_administrator: false,
  is_superadmin: false,
  perms: Permission.ReadAll,
  can_delete: true,
};

describe('UserForm', () => {
  let http: HttpTestingController;

  afterEach(() => http.verify());

  function render(user: UserListItem | null) {
    TestBed.configureTestingModule({
      imports: [UserForm],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideTranslateService()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(UserForm);
    fixture.componentRef.setInput('user', user);
    const saved: UserListItem[] = [];
    fixture.componentInstance.saved.subscribe((result) => saved.push(result));
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const field = <T extends HTMLElement = HTMLInputElement>(name: string) =>
      el.querySelector<T>(`#user-${name}`)!;
    const type = (name: string, value: string) => {
      field(name).value = value;
      field(name).dispatchEvent(new Event(name === 'role' ? 'change' : 'input'));
      fixture.detectChanges();
    };
    const submit = () => {
      el.querySelector<HTMLButtonElement>('button[type=submit]')!.click();
      fixture.detectChanges();
    };
    const toggles = () => [...el.querySelectorAll<HTMLInputElement>('input.toggle')];
    return { fixture, el, field, type, submit, toggles, saved };
  }

  it('FR-97: creates a user with permissions and a repeated password', () => {
    const { type, submit, toggles, saved } = render(null);
    type('username', ' luca ');
    type('email', 'luca@example.com');
    toggles()[0].click();
    toggles()[2].click();
    type('password', 'una password lunga');
    type('password2', 'una password lunga');
    submit();
    const req = http.expectOne({ method: 'POST', url: '/api/v1/users' });
    expect(req.request.body).toEqual({
      username: 'luca',
      email: 'luca@example.com',
      is_administrator: false,
      perms: Permission.ReadAll | Permission.ExportCsv,
      password: 'una password lunga',
    });
    req.flush(LUCA);
    expect(saved).toEqual([LUCA]);
  });

  it('FR-97: nothing is sent until username and password are valid', () => {
    const { el, type, submit } = render(null);
    const message = () => el.querySelector('[role=alert]')?.textContent?.trim();
    submit();
    expect(message()).toBe('users.errors.invalid_username');
    type('username', 'due parole');
    submit();
    expect(message()).toBe('users.errors.invalid_username');
    type('username', 'luca');
    submit();
    expect(message()).toBe('users.errors.password_too_short');
    type('password', 'una password lunga');
    type('password2', 'una password diversa');
    submit();
    expect(message()).toBe('users.errors.password_mismatch');
  });

  it('FR-97: an edit locks the username and keeps the password when empty', () => {
    const { field, toggles, type, submit } = render(LUCA);
    expect([field('username').value, field('username').disabled]).toEqual(['luca', true]);
    expect(toggles().map((toggle) => toggle.checked)).toEqual([true, false, false]);
    type('role', 'administrator');
    expect(toggles()).toEqual([]);
    submit();
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/users/5' });
    expect(req.request.body).toEqual({
      email: 'luca@example.com',
      is_administrator: true,
      perms: Permission.ReadAll,
      password: '',
    });
    req.flush(LUCA);
  });

  it('FR-97: the role of your own account is locked, but still sent', () => {
    const { field, submit } = render({ ...LUCA, is_administrator: true, can_delete: false });
    expect(field<HTMLSelectElement>('role').disabled).toBe(true);
    submit();
    const req = http.expectOne('/api/v1/users/5');
    expect(req.request.body.is_administrator).toBe(true);
    req.flush(LUCA);
  });

  it('FR-97: an error of the backend is shown under its field', () => {
    const { el, fixture, type, submit, saved } = render(LUCA);
    type('email', 'non-valida@');
    submit();
    http
      .expectOne('/api/v1/users/5')
      .flush({ detail: { code: 'invalid_email' } }, { status: 422, statusText: 'Error' });
    fixture.detectChanges();
    expect(el.querySelector('#user-email-error')?.textContent).toContain(
      'users.errors.invalid_email',
    );
    submit();
    http.expectOne('/api/v1/users/5').flush(null, { status: 500, statusText: 'Error' });
    fixture.detectChanges();
    expect(el.querySelector('.alert-error')?.textContent).toContain('users.errors.generic');
    expect(saved).toEqual([]);
  });
});

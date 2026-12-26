import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from './auth.service';
import { Permission, User, hasPermission } from './user.model';

const USER: User = {
  id: 1,
  username: 'mario',
  email: 'mario@example.com',
  is_administrator: false,
  is_superadmin: false,
  perms: Permission.ReadAll,
  locale: 'en',
};

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideTranslateService()],
    });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('FR-01: stores the user after login', () => {
    service.login('mario', 'secret', 'en').subscribe();
    const req = http.expectOne('/api/v1/auth/login');
    expect(req.request.body).toEqual({ username: 'mario', password: 'secret', locale: 'en' });
    req.flush(USER);
    expect(service.isLoggedIn()).toBe(true);
    expect(service.isAdmin()).toBe(false);
  });

  it('FR-03: reports no session when /me answers 401', () => {
    let result: boolean | undefined;
    service.loadSession().subscribe((ok) => (result = ok));
    http.expectOne('/api/v1/auth/me').flush(null, { status: 401, statusText: 'Unauthorized' });
    expect(result).toBe(false);
  });

  it('FR-02: clears the user on logout', () => {
    service.login('mario', 'secret', 'en').subscribe();
    http.expectOne('/api/v1/auth/login').flush(USER);
    service.logout().subscribe();
    http.expectOne('/api/v1/auth/logout').flush(null);
    expect(service.user()).toBeNull();
  });
});

describe('hasPermission', () => {
  it('grants every permission to administrators', () => {
    expect(hasPermission({ ...USER, is_administrator: true, perms: 0 }, Permission.ExportCsv)).toBe(
      true,
    );
  });

  it('checks the bitmask for normal users', () => {
    expect(hasPermission(USER, Permission.ReadAll)).toBe(true);
    expect(hasPermission(USER, Permission.EditAll)).toBe(false);
  });
});

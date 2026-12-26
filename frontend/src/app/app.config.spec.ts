import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslateService } from '@ngx-translate/core';

import { appConfig } from './app.config';
import { AuthService } from './core/auth/auth.service';

describe('appConfig', () => {
  it('FR-I18N: the default language loads with the real providers (no circular dependency)', () => {
    TestBed.configureTestingModule({
      providers: [...appConfig.providers, provideHttpClientTesting()],
    });
    TestBed.inject(AuthService);
    const http = TestBed.inject(HttpTestingController);

    http.expectOne('/i18n/it.json').flush({ nav: { companies: 'Aziende' } });

    expect(TestBed.inject(TranslateService).instant('nav.companies')).toBe('Aziende');
    http.verify();
  });
});

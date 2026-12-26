import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideTranslateService } from '@ngx-translate/core';

import { QUICK_LINKS } from '../../../core/config/quick-links';
import { Login } from './login';

describe('Login', () => {
  it('FR-04: shows every quick link with its icon, opened in a new tab', async () => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        provideTranslateService(),
      ],
    });
    const fixture = TestBed.createComponent(Login);
    await fixture.whenStable();

    const links = [...(fixture.nativeElement as HTMLElement).querySelectorAll('nav a')];

    expect(links.map((a) => a.textContent?.trim())).toEqual(QUICK_LINKS.map((l) => l.label));
    expect(links.map((a) => a.getAttribute('href'))).toEqual(QUICK_LINKS.map((l) => l.url));
    expect(links.map((a) => a.querySelector('app-icon')?.getAttribute('data-icon'))).toEqual(
      QUICK_LINKS.map((l) => l.icon),
    );
    for (const link of links) {
      expect(link.getAttribute('target')).toBe('_blank');
      expect(link.getAttribute('rel')).toBe('noopener noreferrer');
    }
  });
});

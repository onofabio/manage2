import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideTranslateService } from '@ngx-translate/core';
import { of } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import { MenuLabels } from '../auth/user.model';
import { Shell } from './shell';

describe('Shell', () => {
  function createShell(isAdmin = false, menu_labels?: MenuLabels) {
    TestBed.configureTestingModule({
      imports: [Shell],
      providers: [
        provideTranslateService(),
        provideRouter([{ path: '**', children: [] }]),
        {
          provide: AuthService,
          useValue: {
            user: () => ({ username: 'anna', menu_labels }),
            isAdmin: () => isAdmin,
            changePassword: () => of(undefined),
          },
        },
      ],
    });
    const fixture = TestBed.createComponent(Shell);
    fixture.detectChanges();
    return fixture;
  }

  it('FR-65/FR-70: notes and reminders are not in the menu, not even for admins', () => {
    const root = createShell(true).nativeElement as HTMLElement;
    const links = Array.from(root.querySelectorAll('aside a'), (a) => a.getAttribute('href'));

    expect(links).toEqual(['/companies', '/contacts', '/proposals', '/settings', '/users']);
  });

  it('AC-96: the menu shows the names chosen by the administrators', () => {
    const labels = { companies: 'Clienti', contacts: '', proposals: '' };
    const root = createShell(false, labels).nativeElement as HTMLElement;
    const names = Array.from(root.querySelectorAll('aside a'), (a) => a.textContent.trim());
    expect(names).toEqual(['Clienti', 'nav.contacts', 'nav.proposals']);
  });

  it('FR-05: every user changes their own password from the top bar', () => {
    const fixture = createShell();
    const root = fixture.nativeElement as HTMLElement;
    root.querySelector<HTMLElement>('header [data-icon=key]')!.click();
    fixture.detectChanges();
    for (const input of root.querySelectorAll<HTMLInputElement>('input[type=password]')) {
      input.value = 'una nuova password';
      input.dispatchEvent(new Event('input'));
    }
    root.querySelector<HTMLElement>('app-password-form button[type=submit]')!.click();
    fixture.detectChanges();
    expect(root.querySelector('app-password-form')).toBeNull();
    expect(root.querySelector('main [role=status]')?.textContent).toContain('password.changed');
  });

  it('NFR-12: choosing a menu item closes the drawer of small screens', async () => {
    const fixture = createShell();
    const root = fixture.nativeElement as HTMLElement;
    const drawer = root.querySelector<HTMLInputElement>('#main-drawer')!;
    drawer.checked = true;

    root.querySelector<HTMLAnchorElement>('aside a')!.click();
    await fixture.whenStable();

    expect(drawer.checked).toBe(false);
  });
});

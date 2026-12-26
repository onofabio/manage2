import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';

import { Icon, IconName } from '../../shared/icon/icon';
import { AuthService } from '../auth/auth.service';
import { MenuSection } from '../auth/user.model';
import { PasswordForm } from '../auth/password-form/password-form';
import { MenuLabel } from './menu-label/menu-label';

interface NavItem {
  path: string;
  /** Translation key, or the section whose name can be changed (FR-96). */
  label?: string;
  section?: MenuSection;
  icon: IconName;
  adminOnly?: boolean;
}

const NAV_ITEMS: readonly NavItem[] = [
  { path: '/companies', section: 'companies', icon: 'company' },
  { path: '/contacts', section: 'contacts', icon: 'contact' },
  { path: '/proposals', section: 'proposals', icon: 'proposal' },
  { path: '/settings', label: 'nav.settings', icon: 'settings', adminOnly: true },
  { path: '/users', label: 'nav.users', icon: 'users', adminOnly: true },
];

@Component({
  selector: 'app-shell',
  imports: [
    RouterOutlet,
    RouterLink,
    RouterLinkActive,
    TranslatePipe,
    Icon,
    MenuLabel,
    PasswordForm,
  ],
  templateUrl: './shell.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Shell {
  protected readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  protected readonly navItems = computed(() =>
    NAV_ITEMS.filter((item) => !item.adminOnly || this.auth.isAdmin()),
  );

  protected readonly initial = computed(
    () => this.auth.user()?.username.charAt(0).toUpperCase() ?? '',
  );

  /** FR-05: the modal to change one's own password, and its outcome. */
  protected readonly changingPassword = signal(false);
  protected readonly passwordChanged = signal(false);

  protected openPassword(): void {
    this.passwordChanged.set(false);
    this.changingPassword.set(true);
  }

  protected onPasswordChanged(): void {
    this.changingPassword.set(false);
    this.passwordChanged.set(true);
  }

  protected logout(): void {
    this.auth.logout().subscribe(() => void this.router.navigate(['/login']));
  }
}

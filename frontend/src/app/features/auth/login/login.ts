import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { TranslatePipe, TranslateService } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { Locale } from '../../../core/auth/user.model';
import { QUICK_LINKS } from '../../../core/config/quick-links';
import { Icon } from '../../../shared/icon/icon';

/** FR-01 (login with language choice) and FR-04 (quick links). */
@Component({
  selector: 'app-login',
  imports: [Icon, ReactiveFormsModule, TranslatePipe],
  templateUrl: './login.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Login {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly translate = inject(TranslateService);

  protected readonly quickLinks = QUICK_LINKS;
  protected readonly error = signal(false);
  protected readonly loading = signal(false);

  protected readonly form = inject(NonNullableFormBuilder).group({
    username: ['', Validators.required],
    password: ['', Validators.required],
    locale: ['it' as Locale, Validators.required],
  });

  protected changeLocale(): void {
    this.translate.use(this.form.controls.locale.value);
  }

  protected submit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const { username, password, locale } = this.form.getRawValue();
    this.loading.set(true);
    this.error.set(false);
    this.auth.login(username, password, locale).subscribe({
      next: () => void this.router.navigate(['/']),
      error: () => {
        this.error.set(true);
        this.loading.set(false);
      },
    });
  }
}

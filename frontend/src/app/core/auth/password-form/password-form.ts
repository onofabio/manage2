import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  afterNextRender,
  computed,
  inject,
  output,
  signal,
} from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

import { AuthService } from '../auth.service';

type Field = 'current' | 'password' | 'password2';

/** Same limit as the backend (services/users.py). */
const PASSWORD_MIN_LENGTH = 10;

/** Error code (translated as `password.errors.<code>`) and the field it is shown under. */
const ERROR_FIELDS: Record<string, Field> = {
  wrong_current_password: 'current',
  password_unchanged: 'password',
  password_too_short: 'password',
  password_backslash: 'password',
  password_mismatch: 'password2',
};

/** FR-05: every user changes their own password, from the top bar. */
@Component({
  selector: 'app-password-form',
  imports: [ReactiveFormsModule, TranslatePipe],
  templateUrl: './password-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PasswordForm {
  private readonly auth = inject(AuthService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  readonly changed = output<void>();
  readonly closed = output<void>();

  protected readonly username = this.auth.user()?.username ?? '';
  protected readonly minLength = PASSWORD_MIN_LENGTH;
  protected readonly saving = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly errorField = computed(() => ERROR_FIELDS[this.error() ?? ''] ?? null);
  protected readonly form = inject(NonNullableFormBuilder).group({
    current: '',
    password: '',
    password2: '',
  });

  constructor() {
    afterNextRender(() => this.focus('current'));
  }

  protected save(): void {
    if (this.saving()) {
      return;
    }
    const { current, password, password2 } = this.form.getRawValue();
    if (!current) {
      this.fail('wrong_current_password');
    } else if (password.length < PASSWORD_MIN_LENGTH) {
      this.fail('password_too_short');
    } else if (password !== password2) {
      this.fail('password_mismatch');
    } else {
      this.send(current, password);
    }
  }

  private send(current: string, password: string): void {
    this.saving.set(true);
    this.error.set(null);
    this.auth.changePassword(current, password).subscribe({
      next: () => {
        this.saving.set(false);
        this.changed.emit();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const code = (err as HttpErrorResponse).error?.detail?.code as string | undefined;
        this.fail(code && code in ERROR_FIELDS ? code : 'generic');
      },
    });
  }

  private fail(code: string): void {
    this.error.set(code);
    const field = this.errorField();
    if (field) {
      this.focus(field);
    }
  }

  private focus(field: Field): void {
    this.host.nativeElement.querySelector<HTMLElement>(`#own-${field}`)?.focus();
  }
}

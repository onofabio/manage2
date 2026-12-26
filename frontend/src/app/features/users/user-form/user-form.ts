import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  OnInit,
  computed,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

import { Permission } from '../../../core/auth/user.model';
import { PERMISSION_LABELS, UserListItem } from '../user-admin.model';
import { UsersService } from '../users.service';

type Field = 'username' | 'email' | 'role' | 'password' | 'password2';

/** Same limits as the backend (services/users.py). */
const PASSWORD_MIN_LENGTH = 10;
const USERNAME = /^[A-Za-z0-9._@-]{1,50}$/;

/** Error code (translated as `users.errors.<code>`) and the field it is shown under. */
const ERROR_FIELDS: Record<string, Field> = {
  invalid_username: 'username',
  username_exists: 'username',
  invalid_email: 'email',
  cannot_demote_self: 'role',
  password_too_short: 'password',
  password_backslash: 'password',
  password_mismatch: 'password2',
};

/** FR-97: create or edit a user in a modal, password included. */
@Component({
  selector: 'app-user-form',
  imports: [ReactiveFormsModule, TranslatePipe],
  templateUrl: './user-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class UserForm implements OnInit {
  private readonly users = inject(UsersService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  /** The user to edit; null creates a new one. */
  readonly user = input<UserListItem | null>(null);
  readonly saved = output<UserListItem>();
  readonly closed = output<void>();

  protected readonly permissions = PERMISSION_LABELS;
  protected readonly passwordMinLength = PASSWORD_MIN_LENGTH;
  protected readonly saving = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly errorField = computed(() => ERROR_FIELDS[this.error() ?? ''] ?? null);
  /** The current user edits their own account. */
  protected readonly isSelf = computed(() => this.user()?.can_delete === false);
  protected readonly perms = signal(0);

  protected readonly form = inject(NonNullableFormBuilder).group({
    username: '',
    email: '',
    role: 'user' as 'user' | 'administrator',
    password: '',
    password2: '',
  });

  ngOnInit(): void {
    const user = this.user();
    if (user) {
      this.form.patchValue({
        username: user.username,
        email: user.email,
        role: user.is_administrator ? 'administrator' : 'user',
      });
      this.perms.set(user.perms);
      this.form.controls.username.disable();
    }
    if (this.isSelf()) {
      this.form.controls.role.disable();
    }
  }

  protected hasPerm(permission: Permission): boolean {
    return (this.perms() & permission) !== 0;
  }

  protected togglePerm(permission: Permission): void {
    this.perms.update((perms) => perms ^ permission);
  }

  protected save(): void {
    if (this.saving()) {
      return;
    }
    const invalid = this.check();
    if (invalid) {
      this.fail(invalid);
      return;
    }
    const { username, email, role, password } = this.form.getRawValue();
    const data = {
      email: email.trim(),
      is_administrator: role === 'administrator',
      perms: this.perms(),
      password,
    };
    const user = this.user();
    this.saving.set(true);
    this.error.set(null);
    (user
      ? this.users.update(user.id, data)
      : this.users.create({ ...data, username: username.trim() })
    ).subscribe({
      next: (result) => {
        this.saving.set(false);
        this.saved.emit(result);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const code = (err as HttpErrorResponse).error?.detail?.code as string | undefined;
        this.fail(code && code in ERROR_FIELDS ? code : 'generic');
      },
    });
  }

  /** What can be told without asking the backend. */
  private check(): string | null {
    const { username, password, password2 } = this.form.getRawValue();
    if (!this.user() && !USERNAME.test(username.trim())) {
      return 'invalid_username';
    }
    if (!this.user() || password || password2) {
      if (password.length < PASSWORD_MIN_LENGTH) {
        return 'password_too_short';
      }
      if (password !== password2) {
        return 'password_mismatch';
      }
    }
    return null;
  }

  private fail(code: string): void {
    this.error.set(code);
    const field = this.errorField();
    if (field) {
      this.host.nativeElement.querySelector<HTMLElement>(`#user-${field}`)?.focus();
    }
  }
}

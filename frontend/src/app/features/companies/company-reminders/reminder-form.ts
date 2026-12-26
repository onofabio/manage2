import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, of } from 'rxjs';

import { AuthService } from '../../../core/auth/auth.service';
import { Icon } from '../../../shared/icon/icon';
import { UserPicker } from '../../../shared/user-picker/user-picker';
import { CompaniesService } from '../companies.service';
import { CompanyReminder, ReminderOptions } from '../company.model';
import { ALERT_CHOICES, ReminderTypeLabel, alertLabel, defaultDue } from './reminder-labels';

/** `reminders.text` is a TEXT column of a latin1 table (backend REMINDER_TEXT_MAX). */
export const REMINDER_TEXT_MAX = 65535;

type FormError =
  'invalid' | 'invalid_users' | 'users_too_long' | 'text_too_long' | 'forbidden' | 'generic';

const API_CODES: ReadonlySet<string> = new Set([
  'invalid_users',
  'users_too_long',
  'text_too_long',
]);

/**
 * FR-60: create or edit a reminder of a company in a modal. Used by the "Promemoria" tab and
 * by the reminder counter of the company list (FR-71).
 */
@Component({
  selector: 'app-reminder-form',
  imports: [ReactiveFormsModule, TranslatePipe, Icon, ReminderTypeLabel, UserPicker],
  templateUrl: './reminder-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ReminderForm implements OnInit {
  private readonly companies = inject(CompaniesService);
  private readonly username = inject(AuthService).user()?.username ?? '';

  readonly companyId = input.required<number>();
  /** Shown in the title when the form is opened outside the company page. */
  readonly companyName = input('');
  /** The reminder to edit; null creates a new one. */
  readonly reminder = input<CompanyReminder | null>(null);
  readonly saved = output<CompanyReminder>();
  readonly closed = output<void>();

  protected readonly textMax = REMINDER_TEXT_MAX;
  protected readonly saving = signal(false);
  protected readonly error = signal<FormError | null>(null);
  protected readonly options = toSignal(
    this.companies
      .reminderOptions()
      .pipe(catchError(() => of<ReminderOptions>({ types: [], users: [] }))),
    { initialValue: { types: [], users: [] } as ReminderOptions },
  );

  protected readonly form = inject(NonNullableFormBuilder).group({
    due_datetime: ['', Validators.required],
    alert: [0],
    reminder_type: [1, Validators.required],
    text: [
      '',
      [Validators.required, Validators.pattern(/\S/), Validators.maxLength(REMINDER_TEXT_MAX)],
    ],
  });
  /** Assigned users, in their stored order: at least one active (SPEC FR-60). */
  protected readonly users = signal<readonly string[]>([]);
  protected readonly usersTouched = signal(false);
  /** Assignees still among the existing users: the backend asks for at least one. */
  protected readonly hasActiveUser = computed(() => {
    const active = new Set(this.options().users);
    return this.users().some((user) => active.has(user));
  });

  /** Legacy choices, plus the stored value when it is not one of them. */
  protected readonly alertChoices = computed(() => {
    const current = this.reminder()?.alert;
    return current === undefined || ALERT_CHOICES.includes(current)
      ? ALERT_CHOICES
      : [...ALERT_CHOICES, current].sort((a, b) => a - b);
  });
  protected readonly alertLabel = alertLabel;

  ngOnInit(): void {
    const reminder = this.reminder();
    this.form.reset({
      due_datetime: reminder?.due_datetime?.slice(0, 16) ?? defaultDue(),
      alert: reminder?.alert ?? 0,
      reminder_type: reminder?.reminder_type ?? 1,
      text: reminder?.text ?? '',
    });
    this.users.set(reminder ? reminder.users : [this.username].filter(Boolean));
  }

  protected setUsers(users: readonly string[]): void {
    this.usersTouched.set(true);
    this.users.set(users);
  }

  protected save(): void {
    if (this.saving()) {
      return;
    }
    if (this.form.invalid || !this.hasActiveUser()) {
      this.form.markAllAsTouched();
      this.usersTouched.set(true);
      return;
    }
    const value = this.form.getRawValue();
    const data = {
      reminder_type: Number(value.reminder_type),
      text: value.text,
      due_datetime: value.due_datetime,
      alert: Number(value.alert),
      users: [...this.users()],
    };
    const reminder = this.reminder();
    this.saving.set(true);
    this.error.set(null);
    const request = reminder
      ? this.companies.updateReminder(this.companyId(), reminder.id, data)
      : this.companies.createReminder(this.companyId(), data);
    request.subscribe({
      next: (result) => {
        this.saving.set(false);
        this.saved.emit(result);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const response = err as HttpErrorResponse;
        const code = (response.error as { detail?: { code?: string } } | null)?.detail?.code;
        if (response.status === 422) {
          this.error.set(code && API_CODES.has(code) ? (code as FormError) : 'invalid');
        } else {
          this.error.set(response.status === 403 ? 'forbidden' : 'generic');
        }
      },
    });
  }
}

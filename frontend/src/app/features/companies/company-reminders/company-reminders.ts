import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, linkedSignal, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, distinctUntilChanged, filter, map, of, switchMap, tap } from 'rxjs';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { localNow } from '../company-notes/note-form';
import { CompanyContext } from '../company-detail/company-context';
import { CompaniesService } from '../companies.service';
import { CompanyReminder } from '../company.model';
import { ReminderForm } from './reminder-form';
import { ReminderTypeLabel, alertLabel, dueStatus, sortReminders } from './reminder-labels';

/** FR-14 "Promemoria" tab (FR-60, FR-64): the reminders of the company, open ones first. */
@Component({
  selector: 'app-company-reminders',
  imports: [TranslatePipe, DatePipe, DeleteDialog, Icon, ReminderForm, ReminderTypeLabel],
  templateUrl: './company-reminders.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyReminders {
  private readonly companies = inject(CompaniesService);
  protected readonly context = inject(CompanyContext);

  protected readonly loading = signal(true);
  protected readonly error = signal(false);

  private readonly loaded = toSignal(
    toObservable(this.context.company).pipe(
      map((company) => company?.id),
      filter((id): id is number => id !== undefined),
      distinctUntilChanged(),
      tap(() => {
        this.loading.set(true);
        this.error.set(false);
      }),
      switchMap((id) =>
        this.companies.reminders(id).pipe(
          catchError(() => {
            this.error.set(true);
            return of<CompanyReminder[]>([]);
          }),
        ),
      ),
      tap(() => this.loading.set(false)),
    ),
    { initialValue: [] as CompanyReminder[] },
  );
  /** Loaded list, updated in place after a save, a state change or a delete. */
  protected readonly reminders = linkedSignal(() => this.loaded());

  /** Reminder in the modal: undefined = closed, null = new reminder. */
  protected readonly editing = signal<CompanyReminder | null | undefined>(undefined);
  /** Reminder waiting for the delete confirmation. */
  protected readonly deleting = signal<CompanyReminder | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal(false);
  /** Reminders whose state change is in progress, and the last one that failed. */
  protected readonly stateBusy = signal<ReadonlySet<number>>(new Set());
  protected readonly stateError = signal(false);

  protected readonly alertLabel = alertLabel;
  /** Evaluated once per render of the list: good enough for an overdue highlight. */
  protected status(reminder: CompanyReminder) {
    return dueStatus(reminder, localNow());
  }

  protected icsUrl(reminderId: number): string {
    return this.companies.reminderIcsUrl(this.context.company()!.id, reminderId);
  }

  /** FR-62: deleting a reminder still to come sends the cancellation of the invite. */
  protected upcoming(reminder: CompanyReminder): boolean {
    return (reminder.due_datetime?.slice(0, 16) ?? '') > localNow();
  }

  protected onSaved(saved: CompanyReminder): void {
    const previous = this.reminders().find((r) => r.id === saved.id);
    this.adjustOpenCount(previous, saved);
    this.replace(saved);
    this.editing.set(undefined);
  }

  /** FR-64: close or reopen. */
  protected toggleState(reminder: CompanyReminder): void {
    const company = this.context.company();
    if (!company || this.stateBusy().has(reminder.id)) {
      return;
    }
    this.setBusy(reminder.id, true);
    this.stateError.set(false);
    this.companies.setReminderClosed(company.id, reminder.id, !reminder.closed).subscribe({
      next: (saved) => {
        this.setBusy(reminder.id, false);
        this.adjustOpenCount(reminder, saved);
        this.replace(saved);
      },
      error: () => {
        this.setBusy(reminder.id, false);
        this.stateError.set(true);
      },
    });
  }

  protected confirmDelete(): void {
    const reminder = this.deleting();
    const company = this.context.company();
    if (!reminder || !company || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(false);
    this.companies.deleteReminder(company.id, reminder.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.reminders.update((list) => list.filter((r) => r.id !== reminder.id));
        if (!reminder.closed) {
          this.context.addToCount('reminders', -1);
        }
        this.deleting.set(null);
      },
      error: () => {
        this.deleteBusy.set(false);
        this.deleteError.set(true);
      },
    });
  }

  protected cancelDelete(): void {
    this.deleting.set(null);
    this.deleteError.set(false);
  }

  private replace(saved: CompanyReminder): void {
    const others = this.reminders().filter((r) => r.id !== saved.id);
    this.reminders.set(sortReminders([...others, saved]));
  }

  /** The tab counter counts open reminders only (FR-71). */
  private adjustOpenCount(before: CompanyReminder | undefined, after: CompanyReminder): void {
    const wasOpen = before ? !before.closed : false;
    const isOpen = !after.closed;
    if (wasOpen !== isOpen) {
      this.context.addToCount('reminders', isOpen ? 1 : -1);
    }
  }

  private setBusy(id: number, busy: boolean): void {
    this.stateBusy.update((ids) => {
      const next = new Set(ids);
      if (busy) {
        next.add(id);
      } else {
        next.delete(id);
      }
      return next;
    });
  }
}

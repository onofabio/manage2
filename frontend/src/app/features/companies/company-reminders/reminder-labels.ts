import { Pipe, PipeTransform } from '@angular/core';

import { localNow } from '../company-notes/note-form';
import { CompanyReminder } from '../company.model';

/** `alert` value meaning "no notice" (legacy convention). */
export const NO_ALERT = -1;

/** Notice choices of the legacy form, in minutes (FR-60). */
export const ALERT_CHOICES: readonly number[] = [
  NO_ALERT,
  0,
  15,
  30,
  60,
  120,
  180,
  240,
  480,
  720,
  1440,
  2880,
  4320,
  10080,
  20160,
];

export interface AlertLabel {
  key: string;
  params: { count: number };
}

/** Translation key of a notice: the largest whole unit (weeks, days, hours, minutes). */
export function alertLabel(minutes: number): AlertLabel {
  if (minutes < 0) {
    return { key: 'reminders.alerts.none', params: { count: 0 } };
  }
  if (minutes === 0) {
    return { key: 'reminders.alerts.at_due', params: { count: 0 } };
  }
  const units: [number, string][] = [
    [10080, 'weeks'],
    [1440, 'days'],
    [60, 'hours'],
  ];
  for (const [size, unit] of units) {
    if (minutes % size === 0) {
      const count = minutes / size;
      return {
        key: `reminders.alerts.${unit}_${count === 1 ? 'one' : 'other'}`,
        params: { count },
      };
    }
  }
  return {
    key: `reminders.alerts.minutes_${minutes === 1 ? 'one' : 'other'}`,
    params: { count: minutes },
  };
}

/** Legacy reminder types whose English label has a translation under `reminders.types.*`. */
const KNOWN_TYPES: ReadonlySet<string> = new Set(['Call', 'Meeting', 'Email', 'Offer', 'Other']);

/** Translation key of a reminder type; types added later are shown as they are. */
@Pipe({ name: 'reminderTypeLabel' })
export class ReminderTypeLabel implements PipeTransform {
  transform(text: string): string {
    return KNOWN_TYPES.has(text) ? `reminders.types.${text}` : text;
  }
}

export type DueStatus = 'closed' | 'overdue' | 'today' | 'future';

/** Colour of the due date: overdue (error) and due today (warning) for open reminders. */
export function dueStatus(reminder: CompanyReminder, now = localNow()): DueStatus {
  if (reminder.closed) {
    return 'closed';
  }
  const due = reminder.due_datetime?.slice(0, 16) ?? '';
  if (due < now) {
    return 'overdue';
  }
  return due.slice(0, 10) === now.slice(0, 10) ? 'today' : 'future';
}

/** Same order as the backend: open first, soonest due first; then closed, latest first. */
export function sortReminders(reminders: CompanyReminder[]): CompanyReminder[] {
  return [...reminders].sort((a, b) => {
    if (a.closed !== b.closed) {
      return a.closed ? 1 : -1;
    }
    const dueA = a.due_datetime ?? (a.closed ? '' : '\uffff');
    const dueB = b.due_datetime ?? (b.closed ? '' : '\uffff');
    return a.closed
      ? dueB.localeCompare(dueA) || b.id - a.id
      : dueA.localeCompare(dueB) || a.id - b.id;
  });
}

/** Default due date of a new reminder: tomorrow at 9:00. */
export function defaultDue(now = new Date()): string {
  const tomorrow = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 9, 0);
  return localNow(tomorrow);
}

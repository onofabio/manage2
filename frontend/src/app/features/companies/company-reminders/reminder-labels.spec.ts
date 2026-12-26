import { CompanyReminder } from '../company.model';
import { alertLabel, defaultDue, dueStatus, sortReminders } from './reminder-labels';

const reminder = (values: Partial<CompanyReminder>): CompanyReminder => ({
  id: 1,
  reminder_type: 1,
  reminder_type_text: 'Call',
  text: '',
  due_datetime: '2026-12-21T09:00:00',
  alert: 0,
  users: ['anna'],
  creator_user: 'anna',
  closed: false,
  insert_datetime: null,
  last_update_datetime: null,
  ...values,
});

describe('reminder labels', () => {
  it('FR-60: describes the notice with the largest whole unit', () => {
    expect(alertLabel(-1).key).toBe('reminders.alerts.none');
    expect(alertLabel(0).key).toBe('reminders.alerts.at_due');
    expect(alertLabel(15)).toEqual({
      key: 'reminders.alerts.minutes_other',
      params: { count: 15 },
    });
    expect(alertLabel(60)).toEqual({ key: 'reminders.alerts.hours_one', params: { count: 1 } });
    expect(alertLabel(720)).toEqual({ key: 'reminders.alerts.hours_other', params: { count: 12 } });
    expect(alertLabel(2880)).toEqual({ key: 'reminders.alerts.days_other', params: { count: 2 } });
    expect(alertLabel(20160)).toEqual({
      key: 'reminders.alerts.weeks_other',
      params: { count: 2 },
    });
    expect(alertLabel(90)).toEqual({
      key: 'reminders.alerts.minutes_other',
      params: { count: 90 },
    });
  });

  it('highlights overdue and due-today open reminders', () => {
    const now = '2026-12-21T10:00';
    expect(dueStatus(reminder({ due_datetime: '2026-12-21T09:00:00' }), now)).toBe('overdue');
    expect(dueStatus(reminder({ due_datetime: '2026-12-21T18:00:00' }), now)).toBe('today');
    expect(dueStatus(reminder({ due_datetime: '2026-12-22T09:00:00' }), now)).toBe('future');
    expect(dueStatus(reminder({ closed: true, due_datetime: '2026-01-01T09:00:00' }), now)).toBe(
      'closed',
    );
  });

  it('sorts like the backend: open soonest first, then closed latest first', () => {
    const sorted = sortReminders([
      reminder({ id: 1, closed: true, due_datetime: '2025-01-01T09:00:00' }),
      reminder({ id: 2, due_datetime: '2027-01-01T09:00:00' }),
      reminder({ id: 3, closed: true, due_datetime: '2026-06-01T09:00:00' }),
      reminder({ id: 4, due_datetime: '2026-12-01T09:00:00' }),
    ]);
    expect(sorted.map((r) => r.id)).toEqual([4, 2, 3, 1]);
  });

  it('a new reminder is due tomorrow at 9:00', () => {
    expect(defaultDue(new Date(2026, 11, 31, 17, 45))).toBe('2027-01-01T09:00');
  });
});

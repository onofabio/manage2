import { ChangeDetectionStrategy, Component, computed, input, model } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

import { Icon } from '../icon/icon';

/**
 * "Assegnato a" field (SPEC 4.2, FR-60): shows only the assigned users, as chips that can be
 * removed, and a menu to add one of the active users. The legacy `users` table has no active
 * flag, so the active users are the existing ones (`available`). An assigned username that is
 * not among them belongs to a removed user: it stays visible, marked as such, and stays
 * assigned until someone removes it.
 */
@Component({
  selector: 'app-user-picker',
  imports: [TranslatePipe, Icon],
  templateUrl: './user-picker.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class UserPicker {
  /** Assigned usernames, in their stored order. */
  readonly users = model<readonly string[]>([]);
  /** Active users that can be assigned. */
  readonly available = input<readonly string[]>([]);
  /** Accessible name of the group (the field label). */
  readonly label = input.required<string>();
  readonly disabled = input(false);
  readonly invalid = input(false);

  private readonly active = computed(() => new Set(this.available()));
  /** Active users not assigned yet, offered by the "add" menu. */
  protected readonly addable = computed(() => {
    const assigned = new Set(this.users());
    return this.available().filter((user) => !assigned.has(user));
  });

  protected isRemoved(username: string): boolean {
    return !this.active().has(username);
  }

  protected add(select: HTMLSelectElement): void {
    const username = select.value;
    select.value = '';
    if (username && !this.users().includes(username)) {
      this.users.set([...this.users(), username]);
    }
  }

  protected remove(username: string): void {
    this.users.set(this.users().filter((user) => user !== username));
  }
}

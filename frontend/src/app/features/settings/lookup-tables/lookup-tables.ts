import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';
import { Subscription } from 'rxjs';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { NoteTypeLabel } from '../../companies/company-notes/note-type-label';
import { ReminderTypeLabel } from '../../companies/company-reminders/reminder-labels';
import { toSettingsError } from '../forms/settings-form';
import { LOOKUP_TABLES, LookupItem, LookupTable } from '../settings.model';
import { SettingsService } from '../settings.service';
import { LookupForm } from './lookup-form';

/** FR-98 (and FR-46): the choices offered by the forms, one table at a time. */
@Component({
  selector: 'app-lookup-tables',
  imports: [TranslatePipe, DeleteDialog, Icon, LookupForm],
  templateUrl: './lookup-tables.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LookupTables {
  private readonly service = inject(SettingsService);
  private readonly noteLabel = new NoteTypeLabel();
  private readonly reminderLabel = new ReminderTypeLabel();
  private loadingItems?: Subscription;

  protected readonly tables = LOOKUP_TABLES;
  protected readonly table = signal<LookupTable>(LOOKUP_TABLES[0]);
  protected readonly items = signal<LookupItem[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal(false);

  /** Value in the modal: undefined = closed, null = new. */
  protected readonly editing = signal<LookupItem | null | undefined>(undefined);
  protected readonly deleting = signal<LookupItem | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal<string | null>(null);
  protected readonly notice = signal<{ key: string; name: string } | null>(null);

  constructor() {
    this.load();
  }

  protected choose(table: LookupTable): void {
    this.table.set(table);
    this.notice.set(null);
    this.items.set([]);
    this.load();
  }

  /** Translation key of an original English type; null when the name is shown as it is. */
  protected translationOf(item: LookupItem): string | null {
    const { key } = this.table();
    const label =
      key === 'note_types'
        ? this.noteLabel.transform(item.name)
        : key === 'reminder_types'
          ? this.reminderLabel.transform(item.name)
          : item.name;
    return label === item.name ? null : label;
  }

  protected edit(item: LookupItem | null): void {
    this.notice.set(null);
    this.editing.set(item);
  }

  protected onSaved(item: LookupItem): void {
    const key = this.editing() ? 'settings.tables.saved' : 'settings.tables.created';
    this.notice.set({ key, name: item.name });
    this.editing.set(undefined);
    this.load();
  }

  protected askDelete(item: LookupItem): void {
    this.notice.set(null);
    this.deleteError.set(null);
    this.deleting.set(item);
  }

  protected confirmDelete(): void {
    const item = this.deleting();
    if (!item || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(null);
    this.service.deleteItem(this.table(), item.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.deleting.set(null);
        this.notice.set({ key: 'settings.tables.deleted', name: item.name });
        this.load();
      },
      error: (err: unknown) => {
        this.deleteBusy.set(false);
        this.deleteError.set(toSettingsError(err).code);
      },
    });
  }

  private load(): void {
    this.loadingItems?.unsubscribe();
    this.loading.set(true);
    this.loadError.set(false);
    this.loadingItems = this.service.items(this.table()).subscribe({
      next: (items) => {
        this.items.set(items);
        this.loading.set(false);
      },
      error: () => {
        this.loading.set(false);
        this.loadError.set(true);
      },
    });
  }
}

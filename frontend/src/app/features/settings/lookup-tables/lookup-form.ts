import { ChangeDetectionStrategy, Component, OnInit, inject, input, output } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

import { SettingsField } from '../forms/settings-field';
import { SettingsForm } from '../forms/settings-form';
import { LookupItem, LookupTable } from '../settings.model';

/** FR-98: create or rename a value in a modal. */
@Component({
  selector: 'app-lookup-form',
  imports: [ReactiveFormsModule, TranslatePipe, SettingsField],
  templateUrl: './lookup-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LookupForm extends SettingsForm implements OnInit {
  readonly table = input.required<LookupTable>();
  /** The value to edit; null creates a new one. */
  readonly item = input<LookupItem | null>(null);
  /** The name is one of the original English ones, shown translated. */
  readonly translated = input(false);
  readonly stored = output<LookupItem>();
  readonly closed = output<void>();

  protected readonly form = inject(NonNullableFormBuilder).group({ name: '', description: '' });

  ngOnInit(): void {
    const item = this.item();
    if (item) {
      this.form.setValue({ name: item.name, description: item.description });
    }
  }

  protected save(): void {
    const data = this.form.getRawValue();
    if (!data.name.trim()) {
      this.fail({ code: 'name_required', field: 'name' });
      return;
    }
    const item = this.item();
    this.run(
      item
        ? this.service.updateItem(this.table(), item.id, data)
        : this.service.createItem(this.table(), data),
      (result) => this.stored.emit(result),
    );
  }
}

import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

import { Icon } from '../../../shared/icon/icon';

/** Save button of a settings form, with the outcome beside it. */
@Component({
  selector: 'app-settings-actions',
  imports: [TranslatePipe, Icon],
  template: `
    @if (error(); as code) {
      <div role="alert" class="alert alert-error w-full">
        {{ 'settings.errors.' + code | translate }}
      </div>
    }
    <button type="submit" class="btn btn-primary" [disabled]="saving()">
      @if (saving()) {
        <span class="loading loading-spinner loading-sm"></span>
      }
      {{ 'companies.form.save' | translate }}
    </button>
    <span role="status" class="text-success flex items-center gap-1 text-sm font-medium">
      @if (saved()) {
        <app-icon name="check" />
        {{ 'settings.saved' | translate }}
      }
    </span>
  `,
  host: { class: 'flex flex-wrap items-center gap-3' },
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SettingsActions {
  readonly saving = input(false);
  readonly saved = input(false);
  /** Code of an error that belongs to no field. */
  readonly error = input<string | null>(null);
}

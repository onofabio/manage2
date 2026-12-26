import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

import { Settings } from '../settings.model';
import { SettingsService } from '../settings.service';
import { ServerForm } from './server-form';

/** FR-90 and FR-91: servers of the ordinary and of the certified email. */
@Component({
  selector: 'app-email-settings',
  imports: [TranslatePipe, ServerForm],
  template: `
    @if (loadError()) {
      <div role="alert" class="alert alert-error">{{ 'common.load_error' | translate }}</div>
    } @else if (settings(); as all) {
      <div class="flex flex-col gap-6">
        <p class="alert alert-info alert-soft">{{ 'settings.email_legacy' | translate }}</p>
        <div class="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
          <app-server-form kind="mail" [server]="all.mail" />
          <app-server-form kind="pec" [server]="all.pec" />
        </div>
      </div>
    } @else {
      <div class="flex justify-center p-8">
        <span class="loading loading-spinner loading-lg text-primary"></span>
      </div>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EmailSettings {
  protected readonly settings = signal<Settings | null>(null);
  protected readonly loadError = signal(false);

  constructor() {
    inject(SettingsService)
      .load()
      .subscribe({
        next: (settings) => this.settings.set(settings),
        error: () => this.loadError.set(true),
      });
  }
}

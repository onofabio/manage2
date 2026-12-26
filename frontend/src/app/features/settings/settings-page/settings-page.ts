import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';

import { Icon, IconName } from '../../../shared/icon/icon';

interface SettingsTab {
  /** Child route under /settings; the label is `settings.tabs.<path>`. */
  path: string;
  icon: IconName;
}

/** Sections of the settings (SPEC 5.9), each with its own save. */
@Component({
  selector: 'app-settings-page',
  imports: [RouterLink, RouterLinkActive, RouterOutlet, TranslatePipe, Icon],
  templateUrl: './settings-page.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SettingsPage {
  protected readonly tabs: readonly SettingsTab[] = [
    { path: 'general', icon: 'settings' },
    { path: 'email', icon: 'mail' },
    { path: 'proposals', icon: 'proposal' },
    { path: 'invoices', icon: 'invoice' },
    { path: 'layout', icon: 'pdf' },
    { path: 'tables', icon: 'list' },
  ];
}

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { MenuSection } from '../../../core/auth/user.model';
import { SettingsActions } from '../forms/settings-actions';
import { SettingsField } from '../forms/settings-field';
import { SettingsForm } from '../forms/settings-form';
import { GeneralSettings } from '../settings.model';

/** FR-AUTH-03, FR-96, FR-96b: who can delete, names of the menu, recipients of the report. */
@Component({
  selector: 'app-general-settings',
  imports: [ReactiveFormsModule, TranslatePipe, SettingsActions, SettingsField],
  templateUrl: './general-settings.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GeneralSettingsForm extends SettingsForm {
  private readonly auth = inject(AuthService);

  // Proposals are not in the menu (SPEC v0.30): the stored name is sent back untouched.
  protected readonly sections: readonly MenuSection[] = ['companies', 'contacts'];
  protected readonly loaded = signal(false);
  protected readonly loadError = signal(false);

  private readonly builder = inject(NonNullableFormBuilder);
  protected readonly form = this.builder.group({
    only_admin_can_delete: true,
    menu_labels: this.builder.group({ companies: '', contacts: '', proposals: '' }),
    report_recipients: '',
  });

  constructor() {
    super();
    this.service.load().subscribe({
      next: ({ general }) => {
        this.show(general);
        this.loaded.set(true);
      },
      error: () => this.loadError.set(true),
    });
  }

  protected save(): void {
    const { report_recipients, ...data } = this.form.getRawValue();
    const recipients = report_recipients.split(/[\s,;]+/).filter((value) => value !== '');
    this.run(this.service.saveGeneral({ ...data, report_recipients: recipients }), (general) => {
      this.show(general);
      this.auth.setMenuLabels(general.menu_labels);
    });
  }

  private show(general: GeneralSettings): void {
    this.form.setValue({ ...general, report_recipients: general.report_recipients.join('\n') });
  }
}

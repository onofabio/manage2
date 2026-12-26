import { ChangeDetectionStrategy, Component, OnInit, inject, input, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

import { HtmlEditor } from '../../../shared/html-editor/html-editor';
import { SettingsActions } from '../forms/settings-actions';
import { SettingsField } from '../forms/settings-field';
import { SettingsForm } from '../forms/settings-form';
import { MessageKind, MessageSettings } from '../settings.model';

/** FR-92 and FR-93: sender and texts of the emails that carry a proposal or an invoice. */
@Component({
  selector: 'app-message-settings',
  imports: [ReactiveFormsModule, TranslatePipe, HtmlEditor, SettingsActions, SettingsField],
  templateUrl: './message-settings.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MessageSettingsForm extends SettingsForm implements OnInit {
  /** From the route. */
  readonly kind = input.required<MessageKind>();

  protected readonly languages = ['it', 'en'] as const;
  protected readonly loaded = signal(false);
  protected readonly loadError = signal(false);
  protected readonly form = inject(NonNullableFormBuilder).group({
    mode: 'GENERATED' as NonNullable<MessageSettings['mode']>,
    from_name: '',
    from_email: '',
    subject_it: '',
    body_it: '',
    subject_en: '',
    body_en: '',
  });

  ngOnInit(): void {
    this.service.load().subscribe({
      next: (settings) => {
        this.form.patchValue(settings[this.kind()]);
        this.loaded.set(true);
      },
      error: () => this.loadError.set(true),
    });
  }

  protected subject(language: 'it' | 'en') {
    return this.form.controls[`subject_${language}`];
  }

  protected body(language: 'it' | 'en') {
    return this.form.controls[`body_${language}`];
  }

  protected setBody(language: 'it' | 'en', html: string): void {
    this.saved.set(false);
    this.body(language).setValue(html);
  }

  protected save(): void {
    const { mode, ...message } = this.form.getRawValue();
    const data = this.kind() === 'proposals' ? { ...message, mode } : message;
    this.run(this.service.saveMessage(this.kind(), data), (saved) => this.form.patchValue(saved));
  }
}

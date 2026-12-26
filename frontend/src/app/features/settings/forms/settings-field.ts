import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { AbstractControl, FormControl, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

let nextId = 0;

/** One-line field with its label and, below, the error or the hint. */
@Component({
  selector: 'app-settings-field',
  imports: [ReactiveFormsModule, TranslatePipe],
  template: `
    <label class="floating-label">
      <span>{{ label() | translate }}</span>
      <input
        class="input w-full"
        [type]="type()"
        [attr.name]="field()"
        [formControl]="$any(control())"
        [attr.maxlength]="maxlength()"
        [attr.inputmode]="inputmode()"
        [attr.autocomplete]="type() === 'password' ? 'new-password' : 'off'"
        autocapitalize="none"
        spellcheck="false"
        [class.input-error]="error()"
        [attr.aria-invalid]="!!error()"
        [attr.aria-describedby]="error() || hint() ? id : null"
        [placeholder]="label() | translate"
      />
    </label>
    @if (error(); as code) {
      <p [id]="id" role="alert" class="text-error mt-1 text-sm">
        {{ 'settings.errors.' + code | translate }}
      </p>
    } @else if (hint()) {
      <p [id]="id" class="text-base-content/70 mt-1 text-xs">{{ hint()! | translate }}</p>
    }
  `,
  host: { class: 'block min-w-0' },
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SettingsField {
  readonly control = input.required<FormControl<string> | AbstractControl<string>>();
  /** Name of the field in the errors of the API. */
  readonly field = input.required<string>();
  /** Translation keys. */
  readonly label = input.required<string>();
  readonly hint = input<string | null>(null);
  /** Error code of `settings.errors`. */
  readonly error = input<string | null>(null);
  readonly type = input<'text' | 'email' | 'password'>('text');
  readonly inputmode = input<string | null>(null);
  readonly maxlength = input(255);

  protected readonly id = `settings-field-${nextId++}`;
}

import { HttpErrorResponse } from '@angular/common/http';
import { Directive, ElementRef, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';

import { SettingsService } from '../settings.service';

/** Codes with a message in `settings.errors.*`. */
const KNOWN_ERRORS: ReadonlySet<string> = new Set([
  'invalid_characters',
  'invalid_email',
  'invalid_host',
  'invalid_logo',
  'logo_too_big',
  'too_long',
  'name_required',
  'name_exists',
  'in_use',
]);

/** Code (translated as `settings.errors.<code>`) and field, '' = the whole form. */
export interface SettingsError {
  code: string;
  field: string;
}

export function toSettingsError(err: unknown): SettingsError {
  const detail = (err as HttpErrorResponse).error?.detail;
  return KNOWN_ERRORS.has(detail?.code)
    ? { code: detail.code, field: detail.field ?? '' }
    : { code: 'generic', field: '' };
}

/** What the forms of the settings share: one save at a time, its outcome, the wrong field. */
@Directive()
export abstract class SettingsForm {
  protected readonly service = inject(SettingsService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  protected readonly saving = signal(false);
  protected readonly saved = signal(false);
  protected readonly error = signal<SettingsError | null>(null);

  protected errorOf(field: string): string | null {
    const error = this.error();
    return error?.field === field ? error.code : null;
  }

  protected run<T>(request: Observable<T>, done: (result: T) => void): void {
    if (this.saving()) {
      return;
    }
    this.saving.set(true);
    this.saved.set(false);
    this.error.set(null);
    request.subscribe({
      next: (result) => {
        this.saving.set(false);
        this.saved.set(true);
        done(result);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.fail(toSettingsError(err));
      },
    });
  }

  protected fail(error: SettingsError): void {
    this.saved.set(false);
    this.error.set(error);
    if (error.field) {
      this.host.nativeElement.querySelector<HTMLElement>(`[name="${error.field}"]`)?.focus();
    }
  }
}

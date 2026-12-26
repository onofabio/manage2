import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, of } from 'rxjs';

import { Icon } from '../../../shared/icon/icon';
import { CompaniesService } from '../companies.service';
import { CompanyNote, NoteType } from '../company.model';
import { NoteTypeLabel } from './note-type-label';

/** `notes.text` is a TEXT column of a latin1 table (backend NOTE_TEXT_MAX). */
export const NOTE_TEXT_MAX = 65535;

/** Current local time as `YYYY-MM-DDTHH:mm`, the value of a datetime-local input. */
export function localNow(now = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return (
    `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}` +
    `T${pad(now.getHours())}:${pad(now.getMinutes())}`
  );
}

/**
 * FR-70: create or edit a note of a company in a modal. Used by the "Note" tab and by the
 * note counter of the company list (FR-71).
 */
@Component({
  selector: 'app-note-form',
  imports: [ReactiveFormsModule, TranslatePipe, Icon, NoteTypeLabel],
  templateUrl: './note-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NoteForm implements OnInit {
  private readonly companies = inject(CompaniesService);

  readonly companyId = input.required<number>();
  /** Shown in the title when the form is opened outside the company page. */
  readonly companyName = input('');
  /** The note to edit; null creates a new one. */
  readonly note = input<CompanyNote | null>(null);
  readonly saved = output<CompanyNote>();
  readonly closed = output<void>();

  protected readonly textMax = NOTE_TEXT_MAX;
  protected readonly saving = signal(false);
  protected readonly error = signal<'invalid' | 'forbidden' | 'generic' | null>(null);
  protected readonly types = toSignal(
    this.companies.noteTypes().pipe(catchError(() => of<NoteType[]>([]))),
    { initialValue: [] as NoteType[] },
  );

  protected readonly form = inject(NonNullableFormBuilder).group({
    note_datetime: [''],
    note_type: [1, Validators.required],
    text: [
      '',
      [Validators.required, Validators.pattern(/\S/), Validators.maxLength(NOTE_TEXT_MAX)],
    ],
  });

  ngOnInit(): void {
    const note = this.note();
    this.form.reset({
      note_datetime: note?.note_datetime?.slice(0, 16) ?? localNow(),
      note_type: note?.note_type ?? 1,
      text: note?.text ?? '',
    });
  }

  protected save(): void {
    if (this.saving()) {
      return;
    }
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const value = this.form.getRawValue();
    const data = {
      note_type: Number(value.note_type),
      text: value.text,
      note_datetime: value.note_datetime || null,
    };
    const note = this.note();
    this.saving.set(true);
    this.error.set(null);
    const request = note
      ? this.companies.updateNote(this.companyId(), note.id, data)
      : this.companies.createNote(this.companyId(), data);
    request.subscribe({
      next: (result) => {
        this.saving.set(false);
        this.saved.emit(result);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const status = (err as HttpErrorResponse).status;
        this.error.set(status === 422 ? 'invalid' : status === 403 ? 'forbidden' : 'generic');
      },
    });
  }
}

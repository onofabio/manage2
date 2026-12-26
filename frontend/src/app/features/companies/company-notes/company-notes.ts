import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, linkedSignal, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, distinctUntilChanged, filter, map, of, switchMap, tap } from 'rxjs';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { CompanyContext } from '../company-detail/company-context';
import { CompaniesService } from '../companies.service';
import { CompanyNote } from '../company.model';
import { NoteForm } from './note-form';
import { NoteTypeLabel } from './note-type-label';

/** Above this length (or 4 lines) a note is clamped in the list. */
const LONG_NOTE_CHARS = 280;

/** FR-14 "Note" tab (FR-70): the notes of the company, newest first. */
@Component({
  selector: 'app-company-notes',
  imports: [TranslatePipe, DatePipe, DeleteDialog, Icon, NoteForm, NoteTypeLabel],
  templateUrl: './company-notes.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyNotes {
  private readonly companies = inject(CompaniesService);
  protected readonly context = inject(CompanyContext);

  protected readonly loading = signal(true);
  protected readonly error = signal(false);

  private readonly loaded = toSignal(
    toObservable(this.context.company).pipe(
      map((company) => company?.id),
      filter((id): id is number => id !== undefined),
      distinctUntilChanged(),
      tap(() => {
        this.loading.set(true);
        this.error.set(false);
      }),
      switchMap((id) =>
        this.companies.notes(id).pipe(
          catchError(() => {
            this.error.set(true);
            return of<CompanyNote[]>([]);
          }),
        ),
      ),
      tap(() => this.loading.set(false)),
    ),
    { initialValue: [] as CompanyNote[] },
  );
  /** Loaded list, updated in place after a save or a delete. */
  protected readonly notes = linkedSignal(() => this.loaded());

  /** Note in the modal: undefined = closed, null = new note. */
  protected readonly editing = signal<CompanyNote | null | undefined>(undefined);
  /** Note waiting for the delete confirmation. */
  protected readonly deleting = signal<CompanyNote | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal(false);

  /** Long notes are clamped to a few lines until the user expands them. */
  protected readonly expanded = signal<ReadonlySet<number>>(new Set());

  protected isLong(note: CompanyNote): boolean {
    return note.text.length > LONG_NOTE_CHARS || note.text.split('\n').length > 4;
  }

  protected toggle(id: number): void {
    this.expanded.update((ids) => {
      const next = new Set(ids);
      if (!next.delete(id)) {
        next.add(id);
      }
      return next;
    });
  }

  protected onSaved(saved: CompanyNote): void {
    const others = this.notes().filter((n) => n.id !== saved.id);
    if (others.length === this.notes().length) {
      this.context.addToCount('notes', 1);
    }
    this.notes.set(sortNotes([...others, saved]));
    this.editing.set(undefined);
  }

  protected confirmDelete(): void {
    const note = this.deleting();
    const company = this.context.company();
    if (!note || !company || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(false);
    this.companies.deleteNote(company.id, note.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.notes.update((list) => list.filter((n) => n.id !== note.id));
        this.context.addToCount('notes', -1);
        this.deleting.set(null);
      },
      error: () => {
        this.deleteBusy.set(false);
        this.deleteError.set(true);
      },
    });
  }

  protected cancelDelete(): void {
    this.deleting.set(null);
    this.deleteError.set(false);
  }
}

/** Same order as the backend: note date descending, then id descending. */
export function sortNotes(notes: CompanyNote[]): CompanyNote[] {
  return [...notes].sort(
    (a, b) => (b.note_datetime ?? '').localeCompare(a.note_datetime ?? '') || b.id - a.id,
  );
}

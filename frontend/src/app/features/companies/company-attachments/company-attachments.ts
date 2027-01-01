import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, inject, linkedSignal, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { TranslatePipe } from '@ngx-translate/core';
import {
  Observable,
  catchError,
  concatMap,
  distinctUntilChanged,
  filter,
  finalize,
  from,
  map,
  of,
  switchMap,
  tap,
  throwError,
} from 'rxjs';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { CompanyContext } from '../company-detail/company-context';
import { CompaniesService } from '../companies.service';
import { CompanyAttachment } from '../company.model';

/** Same limit and types as the backend, which decides. */
export const MAX_BYTES = 20 * 1024 * 1024;
const EXTENSIONS =
  'pdf doc docx xls xlsx ppt pptx odt ods odp txt csv rtf xml jpg jpeg png gif webp heic eml msg zip p7m';

const REASONS = ['empty_file', 'file_too_big', 'type_not_allowed'];
const SIZE = new Intl.NumberFormat('it-IT', { maximumFractionDigits: 1 });

export function formatSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  return bytes < 1024 * 1024
    ? `${SIZE.format(Math.round(bytes / 1024))} KB`
    : `${SIZE.format(bytes / (1024 * 1024))} MB`;
}

interface Refused {
  name: string;
  reason: string;
}

function reasonOf(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    const code: unknown = error.error?.detail?.code;
    if (typeof code === 'string' && REASONS.includes(code)) {
      return code;
    }
    // The web server refuses larger requests before they reach the application.
    if (error.status === 413) {
      return 'file_too_big';
    }
  }
  return 'generic';
}

/** FR-14 "Allegati" tab (FR-80): the files of the company, newest first. */
@Component({
  selector: 'app-company-attachments',
  imports: [TranslatePipe, DatePipe, DeleteDialog, Icon],
  templateUrl: './company-attachments.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyAttachments {
  private readonly companies = inject(CompaniesService);
  protected readonly context = inject(CompanyContext);

  protected readonly accept = EXTENSIONS.split(' ')
    .map((extension) => `.${extension}`)
    .join(',');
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
        this.companies.attachments(id).pipe(
          catchError(() => {
            this.error.set(true);
            return of<CompanyAttachment[]>([]);
          }),
        ),
      ),
      tap(() => this.loading.set(false)),
    ),
    { initialValue: [] as CompanyAttachment[] },
  );
  protected readonly attachments = linkedSignal(() => this.loaded());

  protected readonly uploading = signal(false);
  /** Files of the last selection that were not accepted. */
  protected readonly refused = signal<readonly Refused[]>([]);

  protected readonly deleting = signal<CompanyAttachment | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal(false);

  protected readonly formatSize = formatSize;

  protected url(attachment: CompanyAttachment): string {
    return this.companies.attachmentUrl(this.context.company()!.id, attachment.id);
  }

  /** The files go one at a time: each is accepted or refused on its own. */
  protected upload(input: HTMLInputElement): void {
    const files = [...(input.files ?? [])];
    // The same file can be chosen again after an error.
    input.value = '';
    const companyId = this.context.company()?.id;
    if (!files.length || companyId === undefined || this.uploading()) {
      return;
    }
    this.uploading.set(true);
    this.refused.set([]);
    from(files)
      .pipe(
        concatMap((file) => this.send(companyId, file)),
        finalize(() => this.uploading.set(false)),
      )
      .subscribe((saved) => {
        if (saved && this.context.company()?.id === companyId) {
          this.attachments.update((list) => [saved, ...list]);
          this.context.addToCount('attachments', 1);
        }
      });
  }

  private send(companyId: number, file: File): Observable<CompanyAttachment | null> {
    const request =
      file.size > MAX_BYTES
        ? throwError(() => new HttpErrorResponse({ status: 413 }))
        : this.companies.addAttachment(companyId, file);
    return request.pipe(
      catchError((error: unknown) => {
        this.refused.update((list) => [...list, { name: file.name, reason: reasonOf(error) }]);
        return of(null);
      }),
    );
  }

  protected confirmDelete(): void {
    const attachment = this.deleting();
    const company = this.context.company();
    if (!attachment || !company || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(false);
    this.companies.deleteAttachment(company.id, attachment.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.attachments.update((list) => list.filter((a) => a.id !== attachment.id));
        this.context.addToCount('attachments', -1);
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

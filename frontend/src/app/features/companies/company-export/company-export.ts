import { HttpErrorResponse, HttpResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  OnInit,
  afterNextRender,
  computed,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { TranslatePipe } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { Icon } from '../../../shared/icon/icon';
import { CompaniesService } from '../companies.service';
import { CompanyListQuery, ExportFormat } from '../company.model';
import {
  ALL_FIELDS,
  DEFAULT_FIELDS,
  EXPORT_GROUPS,
  NEEDS_OPT_OUT,
  fieldLabel,
} from './export-fields';

interface Choice {
  format: ExportFormat;
  fields: readonly string[];
}

const storageKey = (username: string) => `manage2.companies.export.${username}`;

/** FR-21: the choice is remembered per user; unknown or damaged values are ignored. */
function loadChoice(username: string | undefined): Choice {
  const choice: Choice = { format: 'xlsx', fields: DEFAULT_FIELDS };
  if (!username) {
    return choice;
  }
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey(username)) ?? '{}') as Partial<Choice>;
    const fields = ALL_FIELDS.filter((field) => saved.fields?.includes(field));
    return {
      format: saved.format === 'csv' ? 'csv' : choice.format,
      fields: fields.length ? fields : choice.fields,
    };
  } catch {
    return choice;
  }
}

function saveFile(response: HttpResponse<Blob>, fallback: string): void {
  const disposition = response.headers.get('Content-Disposition') ?? '';
  const link = document.createElement('a');
  link.href = URL.createObjectURL(response.body!);
  link.download = /filename="([^"]+)"/.exec(disposition)?.[1] ?? fallback;
  link.click();
  URL.revokeObjectURL(link.href);
}

/** FR-21: format and fields of the export of the companies shown by the list. */
@Component({
  selector: 'app-company-export',
  imports: [TranslatePipe, Icon],
  templateUrl: './company-export.html',
  host: { '(document:keydown.escape)': 'closed.emit()' },
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyExport implements OnInit {
  private readonly companies = inject(CompaniesService);
  private readonly username = inject(AuthService).user()?.username;
  private readonly destroyRef = inject(DestroyRef);

  /** Filters and sorting of the list; the page is not sent. */
  readonly query = input.required<CompanyListQuery>();
  /** Companies counted by the list. */
  readonly total = input.required<number>();
  readonly closed = output<void>();

  protected readonly groups = EXPORT_GROUPS;
  protected readonly label = fieldLabel;
  protected readonly formats: readonly ExportFormat[] = ['xlsx', 'csv'];
  protected readonly format = signal<ExportFormat>('xlsx');
  private readonly selected = signal<ReadonlySet<string>>(new Set(DEFAULT_FIELDS));
  protected readonly count = computed(() => this.selected().size);
  private readonly optOutForced = computed(() =>
    NEEDS_OPT_OUT.some((field) => this.selected().has(field)),
  );
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);

  private readonly cancelButton = viewChild.required<ElementRef<HTMLButtonElement>>('cancelButton');

  constructor() {
    const opener = document.activeElement;
    afterNextRender(() => this.cancelButton().nativeElement.focus());
    this.destroyRef.onDestroy(() => {
      if (opener instanceof HTMLElement && opener.isConnected) {
        opener.focus();
      }
    });
  }

  ngOnInit(): void {
    const choice = loadChoice(this.username);
    this.format.set(choice.format);
    this.selected.set(new Set(choice.fields));
  }

  protected isChecked(field: string): boolean {
    return this.selected().has(field) || this.isForced(field);
  }

  protected isForced(field: string): boolean {
    return field === 'contact_opt_out' && this.optOutForced();
  }

  protected toggle(field: string): void {
    const fields = new Set(this.selected());
    if (!fields.delete(field)) {
      fields.add(field);
    }
    this.choose(fields);
  }

  protected selectAll(): void {
    this.choose(new Set(ALL_FIELDS));
  }

  protected selectDefaults(): void {
    this.choose(new Set(DEFAULT_FIELDS));
  }

  protected setFormat(format: ExportFormat): void {
    this.format.set(format);
    this.save();
  }

  private choose(fields: ReadonlySet<string>): void {
    this.selected.set(fields);
    this.save();
  }

  private save(): void {
    if (this.username) {
      const choice: Choice = { format: this.format(), fields: [...this.selected()] };
      localStorage.setItem(storageKey(this.username), JSON.stringify(choice));
    }
  }

  protected download(): void {
    if (this.busy() || !this.count()) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    const format = this.format();
    const fields = ALL_FIELDS.filter((field) => this.isChecked(field));
    // Closing the dialog cancels the request.
    this.companies
      .exportCompanies(this.query(), format, fields)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (response) => {
          saveFile(response, `export.${format}`);
          this.closed.emit();
        },
        error: (error: HttpErrorResponse) => {
          this.busy.set(false);
          this.error.set(
            error.status === 403 ? 'companies.export.forbidden' : 'companies.export.error',
          );
        },
      });
  }
}

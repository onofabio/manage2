import { DatePipe } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
  linkedSignal,
  signal,
} from '@angular/core';
import { takeUntilDestroyed, toObservable, toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, debounceTime, map, of, switchMap, tap } from 'rxjs';

import { AuthService } from '../../../core/auth/auth.service';
import { Permission, hasPermission } from '../../../core/auth/user.model';
import { MenuLabel } from '../../../core/layout/menu-label/menu-label';
import { Icon } from '../../../shared/icon/icon';
import { CompaniesService } from '../companies.service';
import { CompanyExport } from '../company-export/company-export';
import {
  CompanyFilters,
  CompanyListItem,
  CompanyListQuery,
  CompanySortField,
  EMPTY_FILTERS,
  KNOWN_STATUSES,
  Page,
} from '../company.model';
import { loadListState, saveListState } from '../company-list-state';
import { NoteForm } from '../company-notes/note-form';
import { ProposalForm } from '../company-proposals/proposal-form';
import { ReminderForm } from '../company-reminders/reminder-form';

interface Column {
  /** One sort button for each field shown in the column. */
  sorts: { field: CompanySortField; label: string }[];
  /** Columns without a width share the space that is left. */
  width?: string;
}

/** FR-10 company list, FR-11 search, FR-12 filters (remembered per user). */
@Component({
  selector: 'app-company-list',
  imports: [
    ReactiveFormsModule,
    RouterLink,
    TranslatePipe,
    DatePipe,
    Icon,
    NoteForm,
    ReminderForm,
    ProposalForm,
    MenuLabel,
    CompanyExport,
  ],
  templateUrl: './company-list.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyList {
  private readonly companies = inject(CompaniesService);
  private readonly router = inject(Router);
  private readonly user = inject(AuthService).user();
  private readonly username = this.user?.username;
  /** FR-21: only a visual aid, the backend decides. */
  protected readonly canExport = hasPermission(this.user, Permission.ExportCsv);
  protected readonly exporting = signal(false);

  protected readonly columns: Column[] = [
    { sorts: [{ field: 'company', label: 'companies.fields.company' }] },
    { sorts: [{ field: 'contact', label: 'companies.fields.contact' }], width: '14%' },
    {
      sorts: [
        { field: 'city', label: 'companies.fields.city' },
        { field: 'province', label: 'companies.fields.province' },
        { field: 'nation', label: 'companies.fields.nation' },
      ],
      width: '13%',
    },
    {
      sorts: [
        { field: 'status', label: 'companies.fields.status' },
        { field: 'insert_datetime', label: 'companies.fields.insert_datetime' },
      ],
      width: '8.5rem',
    },
    {
      sorts: [{ field: 'assigned_users', label: 'companies.fields.assigned_users' }],
      width: '14%',
    },
    { sorts: [{ field: 'proposal_count', label: 'companies.fields.counters' }], width: '13.25rem' },
  ];
  protected readonly sortFields = this.columns.flatMap((column) => column.sorts);
  protected readonly pageSizes = [25, 50, 100, 200];
  /** Legacy data may hold statuses outside the fixed list: those are shown as they are. */
  protected readonly knownStatuses = KNOWN_STATUSES;

  protected readonly query = signal<CompanyListQuery>(loadListState(this.username));
  protected readonly loading = signal(true);
  protected readonly error = signal(false);
  protected readonly showFilters = signal(false);

  protected readonly options = toSignal(
    this.companies.filterOptions().pipe(catchError(() => of(null))),
    { initialValue: null },
  );

  private readonly result = toSignal(
    toObservable(this.query).pipe(
      tap(() => {
        this.loading.set(true);
        this.error.set(false);
      }),
      switchMap((query) =>
        this.companies.list(query).pipe(
          catchError(() => {
            this.error.set(true);
            return of<Page<CompanyListItem> | null>(null);
          }),
        ),
      ),
      tap(() => this.loading.set(false)),
    ),
    { initialValue: null },
  );

  /** Rows of the page, updated in place when a note or a reminder is added from the list. */
  protected readonly items = linkedSignal(() => this.result()?.items ?? []);
  /** Company whose quick "new note" modal is open (FR-71). */
  protected readonly noteFor = signal<CompanyListItem | null>(null);
  /** Company whose quick "new proposal" modal is open (FR-71). */
  protected readonly proposalFor = signal<CompanyListItem | null>(null);
  /** Company whose quick "new reminder" modal is open (FR-71). */
  protected readonly reminderFor = signal<CompanyListItem | null>(null);
  protected readonly total = computed(() => this.result()?.total ?? 0);
  protected readonly pageCount = computed(() =>
    Math.max(1, Math.ceil(this.total() / this.query().page_size)),
  );
  protected readonly activeFilterCount = computed(() => {
    const q = this.query();
    return (Object.keys(EMPTY_FILTERS) as (keyof CompanyFilters)[]).filter(
      (key) => key !== 'search' && q[key] !== '',
    ).length;
  });

  /** Name of the company just deleted from its page (FR-19); null = no message. */
  protected readonly deletedCompany = signal<string | null>(
    (this.router.currentNavigation()?.extras.state?.['deletedCompany'] as string | undefined) ??
      null,
  );

  protected readonly searchControl = inject(NonNullableFormBuilder).control(this.query().search);
  protected readonly filtersForm = inject(NonNullableFormBuilder).group({
    active: [this.query().active],
    type: [this.query().type],
    assigned_user: [this.query().assigned_user],
    priority: [this.query().priority],
    status: [this.query().status],
    telephone: [this.query().telephone],
    vat: [this.query().vat],
    referrer: [this.query().referrer],
  });

  constructor() {
    this.searchControl.valueChanges
      .pipe(debounceTime(300), takeUntilDestroyed())
      .subscribe((search) => this.update({ search }));

    this.filtersForm.valueChanges
      .pipe(
        debounceTime(300),
        map(() => this.filtersForm.getRawValue()),
        takeUntilDestroyed(),
      )
      .subscribe((filters) => {
        const q = this.query();
        const changed = (Object.keys(filters) as (keyof typeof filters)[]).some(
          (key) => filters[key] !== q[key],
        );
        if (changed) {
          this.update(filters);
        }
      });

    effect(() => saveListState(this.username, this.query()));
  }

  /** FR-71: the note counter of an editable company opens the new-note modal. */
  protected newNote(company: CompanyListItem): void {
    this.noteFor.set(company);
  }

  protected onNoteSaved(): void {
    const company = this.noteFor();
    if (company) {
      this.items.update((items) =>
        items.map((c) => (c.id === company.id ? { ...c, note_count: c.note_count + 1 } : c)),
      );
    }
    this.noteFor.set(null);
  }

  /** FR-71: the proposal counter of an editable company opens the new-proposal modal. */
  protected newProposal(company: CompanyListItem): void {
    this.proposalFor.set(company);
  }

  protected onProposalSaved(): void {
    const company = this.proposalFor();
    if (company) {
      // FR-DATA-03: a new proposal makes the company active.
      this.items.update((items) =>
        items.map((c) =>
          c.id === company.id ? { ...c, proposal_count: c.proposal_count + 1, active: true } : c,
        ),
      );
    }
    this.proposalFor.set(null);
  }

  /** FR-71: the reminder counter of an editable company opens the new-reminder modal. */
  protected newReminder(company: CompanyListItem): void {
    this.reminderFor.set(company);
  }

  protected onReminderSaved(): void {
    const company = this.reminderFor();
    if (company) {
      this.items.update((items) =>
        items.map((c) =>
          c.id === company.id ? { ...c, reminder_count: c.reminder_count + 1 } : c,
        ),
      );
    }
    this.reminderFor.set(null);
  }

  protected open(id: number): void {
    void this.router.navigate(['/companies', id]);
  }

  protected sortBy(field: CompanySortField): void {
    const q = this.query();
    const direction = q.sort === field && q.direction === 'asc' ? 'desc' : 'asc';
    this.query.set({ ...q, sort: field, direction, page: 1 });
  }

  /** Sort field chosen from the list shown with the cards: the direction does not change. */
  protected setSort(field: CompanySortField): void {
    this.query.update((q) => ({ ...q, sort: field, page: 1 }));
  }

  protected ariaSort(column: Column): 'ascending' | 'descending' | 'none' {
    const q = this.query();
    if (!column.sorts.some((sort) => sort.field === q.sort)) {
      return 'none';
    }
    return q.direction === 'asc' ? 'ascending' : 'descending';
  }

  protected goToPage(page: number): void {
    const target = Math.min(Math.max(1, page), this.pageCount());
    if (target !== this.query().page) {
      this.query.update((q) => ({ ...q, page: target }));
    }
  }

  protected setPageSize(value: string): void {
    this.query.update((q) => ({ ...q, page_size: Number(value), page: 1 }));
  }

  protected resetFilters(): void {
    this.searchControl.setValue('', { emitEvent: false });
    const empty = Object.fromEntries(
      Object.keys(this.filtersForm.controls).map((key) => [key, '']),
    ) as typeof this.filtersForm.value;
    this.filtersForm.patchValue(empty, { emitEvent: false });
    this.query.update((q) => ({ ...q, ...EMPTY_FILTERS, page: 1 }));
  }

  private update(changes: Partial<CompanyFilters>): void {
    this.query.update((q) => ({ ...q, ...changes, page: 1 }));
  }
}

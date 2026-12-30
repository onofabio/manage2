import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed, toObservable, toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, debounceTime, of, switchMap, tap } from 'rxjs';

import { AuthService } from '../../../core/auth/auth.service';
import { MenuLabel } from '../../../core/layout/menu-label/menu-label';
import { hasPermission, Permission } from '../../../core/auth/user.model';
import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon, IconName } from '../../../shared/icon/icon';
import { loadSavedQuery, saveQuery } from '../../../shared/list-state';
import { CompaniesService } from '../../companies/companies.service';
import { ContactForm } from '../../companies/company-contacts/contact-form';
import { ContactPhones } from '../../companies/company-contacts/contact-phones';
import { CompanyContact, Page } from '../../companies/company.model';
import {
  ContactCompany,
  ContactFilters,
  ContactListItem,
  ContactListQuery,
  ContactSortField,
  DEFAULT_CONTACT_QUERY,
  EMPTY_CONTACT_FILTERS,
} from '../contact.model';
import { ContactsService } from '../contacts.service';

interface Sort {
  field: ContactSortField;
  label: string;
  /** Shown in the header instead of the label, which stays for screen readers. */
  icon?: IconName;
}

/** A column may hold two fields, one above the other, each with its own sort button. */
interface Column {
  /** Empty = the note, which cannot be sorted. */
  sorts: Sort[];
  /** Share of the table; without it the column takes the space left. */
  width?: string;
}

/** FR-30 contact list with search and filters; FR-31 create, edit and delete. */
@Component({
  selector: 'app-contact-list',
  imports: [
    ReactiveFormsModule,
    RouterLink,
    TranslatePipe,
    DeleteDialog,
    Icon,
    ContactForm,
    ContactPhones,
    MenuLabel,
  ],
  templateUrl: './contact-list.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ContactList {
  private readonly contacts = inject(ContactsService);
  private readonly companies = inject(CompaniesService);
  private readonly user = inject(AuthService).user();

  protected readonly columns: Column[] = [
    {
      sorts: [
        { field: 'name', label: 'contacts.name' },
        { field: 'role', label: 'companies.fields.contact_role' },
      ],
      width: '19%',
    },
    { sorts: [{ field: 'company', label: 'contacts.company' }], width: '15%' },
    { sorts: [{ field: 'email', label: 'companies.fields.email' }], width: '20%' },
    {
      sorts: [
        { field: 'phone', label: 'companies.fields.telephone' },
        { field: 'mobile', label: 'companies.fields.contact_phone' },
      ],
      width: '16%',
    },
    { sorts: [] },
    {
      sorts: [{ field: 'reminder_count', label: 'companies.tabs.reminders', icon: 'reminder' }],
      width: '4.5rem',
    },
  ];
  protected readonly sortFields = this.columns.flatMap((column) => column.sorts);
  protected readonly pageSizes = [25, 50, 100, 200];
  /** Without both permissions a contact must have a company, or the user could not see it. */
  protected readonly companyRequired = !(
    hasPermission(this.user, Permission.ReadAll) && hasPermission(this.user, Permission.EditAll)
  );

  protected readonly query = signal<ContactListQuery>(
    loadSavedQuery('contacts', this.user?.username, DEFAULT_CONTACT_QUERY),
  );
  /** Changes after a save or a delete, to load the page again. */
  private readonly revision = signal(0);
  protected readonly loading = signal(true);
  protected readonly error = signal(false);
  protected readonly showFilters = signal(false);

  /** The users of the "assigned to" filter are the same as in the company list. */
  protected readonly options = toSignal(
    this.companies.filterOptions().pipe(catchError(() => of(null))),
    { initialValue: null },
  );

  private readonly result = toSignal(
    toObservable(computed(() => ({ query: this.query(), revision: this.revision() }))).pipe(
      tap(() => {
        this.loading.set(true);
        this.error.set(false);
      }),
      switchMap(({ query }) =>
        this.contacts.list(query).pipe(
          catchError(() => {
            this.error.set(true);
            return of<Page<ContactListItem> | null>(null);
          }),
        ),
      ),
      tap((page) => {
        this.loading.set(false);
        // The last row of the last page was deleted: go back to the page that is now the last.
        const last = page ? Math.max(1, Math.ceil(page.total / page.page_size)) : 1;
        if (page && page.items.length === 0 && this.query().page > last) {
          this.goToPage(last);
        }
      }),
    ),
    { initialValue: null },
  );

  protected readonly items = computed(() => this.result()?.items ?? []);
  protected readonly total = computed(() => this.result()?.total ?? 0);
  protected readonly pageCount = computed(() =>
    Math.max(1, Math.ceil(this.total() / this.query().page_size)),
  );
  protected readonly activeFilterCount = computed(() => {
    const q = this.query();
    return (Object.keys(EMPTY_CONTACT_FILTERS) as (keyof ContactFilters)[]).filter(
      (key) => key !== 'search' && q[key] !== '',
    ).length;
  });

  /** Contact in the modal: undefined = closed, null = new contact. */
  protected readonly editing = signal<ContactListItem | null | undefined>(undefined);
  /** Computed, so that the form gets the same object until another contact is opened. */
  protected readonly editingCompany = computed<ContactCompany | null>(() => {
    const contact = this.editing();
    return contact?.company_id ? { id: contact.company_id, company: contact.company } : null;
  });
  /** Contact waiting for the delete confirmation. */
  protected readonly deleting = signal<ContactListItem | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal(false);
  /** Outcome of the last action: the saved contact may be on another page of the list. */
  protected readonly notice = signal<{ key: string; name: string } | null>(null);

  protected readonly searchControl = inject(NonNullableFormBuilder).control(this.query().search);
  protected readonly filtersForm = inject(NonNullableFormBuilder).group({
    assigned_user: [this.query().assigned_user],
    has_company: [this.query().has_company],
    key_contact: [this.query().key_contact],
    opt_out: [this.query().opt_out],
  });

  constructor() {
    this.searchControl.valueChanges
      .pipe(debounceTime(300), takeUntilDestroyed())
      .subscribe((search) => this.update({ search }));
    this.filtersForm.valueChanges
      .pipe(takeUntilDestroyed())
      .subscribe(() => this.update(this.filtersForm.getRawValue()));

    effect(() => saveQuery('contacts', this.user?.username, this.query()));
  }

  protected vcardUrl(contactId: number): string {
    return this.companies.contactVcardUrl(contactId);
  }

  /** Last name first, as the list is sorted. */
  protected listName(contact: CompanyContact): string {
    return [contact.last_name, contact.first_name].filter((part) => part).join(' ');
  }

  protected edit(contact: ContactListItem | null): void {
    this.notice.set(null);
    this.editing.set(contact);
  }

  protected onSaved(saved: CompanyContact): void {
    const key = this.editing() ? 'contacts.saved' : 'contacts.created';
    this.notice.set({ key, name: this.listName(saved) });
    this.editing.set(undefined);
    this.reload();
  }

  protected askDelete(contact: ContactListItem): void {
    this.notice.set(null);
    this.deleteError.set(false);
    this.deleting.set(contact);
  }

  protected confirmDelete(): void {
    const contact = this.deleting();
    if (!contact || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(false);
    this.contacts.delete(contact.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.deleting.set(null);
        this.notice.set({ key: 'contacts.deleted', name: this.listName(contact) });
        this.reload();
      },
      error: () => {
        this.deleteBusy.set(false);
        this.deleteError.set(true);
      },
    });
  }

  protected sortBy(field: ContactSortField): void {
    const q = this.query();
    const direction = q.sort === field && q.direction === 'asc' ? 'desc' : 'asc';
    this.query.set({ ...q, sort: field, direction, page: 1 });
  }

  /** Sort field chosen from the list shown with the cards: the direction does not change. */
  protected setSort(field: ContactSortField): void {
    this.query.update((q) => ({ ...q, sort: field, page: 1 }));
  }

  protected ariaSort(column: Column): 'ascending' | 'descending' | 'none' | null {
    const q = this.query();
    if (column.sorts.length === 0) {
      return null;
    }
    if (!column.sorts.some((sort) => sort.field === q.sort)) {
      return 'none';
    }
    return q.direction === 'asc' ? 'ascending' : 'descending';
  }

  protected goToPage(page: number): void {
    this.query.update((q) => ({ ...q, page: Math.max(1, page) }));
  }

  protected setPageSize(value: string): void {
    this.query.update((q) => ({ ...q, page_size: Number(value), page: 1 }));
  }

  protected resetFilters(): void {
    this.searchControl.setValue('', { emitEvent: false });
    this.filtersForm.reset(
      { assigned_user: '', has_company: '', key_contact: '', opt_out: '' },
      { emitEvent: false },
    );
    this.update(EMPTY_CONTACT_FILTERS);
  }

  private update(changes: Partial<ContactFilters>): void {
    this.query.update((q) => ({ ...q, ...changes, page: 1 }));
  }

  private reload(): void {
    this.revision.update((n) => n + 1);
  }
}

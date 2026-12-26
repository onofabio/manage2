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
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, debounceTime, of, switchMap, tap } from 'rxjs';

import { AuthService } from '../../../core/auth/auth.service';
import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { loadSavedQuery, saveQuery } from '../../../shared/list-state';
import { Page } from '../../companies/company.model';
import {
  DEFAULT_USER_QUERY,
  EMPTY_USER_FILTERS,
  PERMISSION_LABELS,
  PermissionLabel,
  UserDeletionSummary,
  UserFilters,
  UserListItem,
  UserListQuery,
  UserSortField,
} from '../user-admin.model';
import { UserForm } from '../user-form/user-form';
import { UsersService } from '../users.service';

interface Column {
  field: UserSortField;
  label: string;
  width: string;
}

/** FR-97: users of the application, with search, role filter, create, edit and delete. */
@Component({
  selector: 'app-user-list',
  imports: [ReactiveFormsModule, TranslatePipe, DeleteDialog, Icon, UserForm],
  templateUrl: './user-list.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class UserList {
  private readonly users = inject(UsersService);
  private readonly currentUsername = inject(AuthService).user()?.username;

  protected readonly columns: Column[] = [
    { field: 'username', label: 'users.username', width: '24%' },
    { field: 'email', label: 'users.email', width: '28%' },
    { field: 'role', label: 'users.role', width: '18%' },
  ];
  protected readonly pageSizes = [25, 50, 100, 200];

  protected readonly query = signal<UserListQuery>(
    loadSavedQuery('users', this.currentUsername, DEFAULT_USER_QUERY),
  );
  /** Changes after a save or a delete, to load the page again. */
  private readonly revision = signal(0);
  protected readonly loading = signal(true);
  protected readonly error = signal(false);

  private readonly result = toSignal(
    toObservable(computed(() => ({ query: this.query(), revision: this.revision() }))).pipe(
      tap(() => {
        this.loading.set(true);
        this.error.set(false);
      }),
      switchMap(({ query }) =>
        this.users.list(query).pipe(
          catchError(() => {
            this.error.set(true);
            return of<Page<UserListItem> | null>(null);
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

  /** User in the modal: undefined = closed, null = new user. */
  protected readonly editing = signal<UserListItem | null | undefined>(undefined);
  /** User waiting for the delete confirmation, and what is assigned to them. */
  protected readonly deleting = signal<UserListItem | null>(null);
  protected readonly summary = signal<UserDeletionSummary | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal<string | null>(null);
  protected readonly notice = signal<{ key: string; name: string } | null>(null);

  protected readonly filtersForm = inject(NonNullableFormBuilder).group({
    search: [this.query().search],
    administrator: [this.query().administrator],
  });

  constructor() {
    this.filtersForm.controls.search.valueChanges
      .pipe(debounceTime(300), takeUntilDestroyed())
      .subscribe((search) => this.update({ search }));
    this.filtersForm.controls.administrator.valueChanges
      .pipe(takeUntilDestroyed())
      .subscribe((administrator) => this.update({ administrator }));

    effect(() => saveQuery('users', this.currentUsername, this.query()));
  }

  protected permissionsOf(user: UserListItem): PermissionLabel[] {
    return PERMISSION_LABELS.filter((permission) => (user.perms & permission.value) !== 0);
  }

  protected edit(user: UserListItem | null): void {
    this.notice.set(null);
    this.editing.set(user);
  }

  protected onSaved(saved: UserListItem): void {
    const key = this.editing() ? 'users.saved' : 'users.created';
    this.notice.set({ key, name: saved.username });
    this.editing.set(undefined);
    this.reload();
  }

  protected askDelete(user: UserListItem): void {
    this.notice.set(null);
    this.deleteError.set(null);
    this.summary.set(null);
    this.deleting.set(user);
    this.users.deletionSummary(user.id).subscribe({
      next: (summary) => {
        if (this.deleting() === user) {
          this.summary.set(summary);
        }
      },
      error: () => {
        if (this.deleting() === user) {
          this.deleteError.set('users.delete_load_error');
        }
      },
    });
  }

  protected confirmDelete(): void {
    const user = this.deleting();
    if (!user || !this.summary() || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(null);
    this.users.delete(user.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.deleting.set(null);
        this.notice.set({ key: 'users.deleted', name: user.username });
        this.reload();
      },
      error: () => {
        this.deleteBusy.set(false);
        this.deleteError.set('users.delete_error');
      },
    });
  }

  protected sortBy(field: UserSortField): void {
    const q = this.query();
    const direction = q.sort === field && q.direction === 'asc' ? 'desc' : 'asc';
    this.query.set({ ...q, sort: field, direction, page: 1 });
  }

  /** Sort field chosen from the list shown with the cards: the direction does not change. */
  protected setSort(field: UserSortField): void {
    this.query.update((q) => ({ ...q, sort: field, page: 1 }));
  }

  protected ariaSort(field: UserSortField): 'ascending' | 'descending' | 'none' {
    const q = this.query();
    if (q.sort !== field) {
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
    this.filtersForm.reset(EMPTY_USER_FILTERS, { emitEvent: false });
    this.update(EMPTY_USER_FILTERS);
  }

  private update(changes: Partial<UserFilters>): void {
    this.query.update((q) => ({ ...q, ...changes, page: 1 }));
  }

  private reload(): void {
    this.revision.update((n) => n + 1);
  }
}

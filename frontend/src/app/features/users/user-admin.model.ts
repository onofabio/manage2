import { Permission } from '../../core/auth/user.model';
import { SortDirection } from '../companies/company.model';

/** Row of the users page (backend UserListItem). */
export interface UserListItem {
  id: number;
  username: string;
  email: string;
  is_administrator: boolean;
  is_superadmin: boolean;
  /** Bitmask of the permissions of this application only. */
  perms: number;
  /** False on the account of the current user, which can be neither deleted nor demoted. */
  can_delete: boolean;
}

/** Backend UserUpdate. An empty password leaves the current one. */
export interface UserData {
  email: string;
  is_administrator: boolean;
  perms: number;
  password: string;
}

/** Backend UserCreate: the username cannot be changed afterwards. */
export interface NewUserData extends UserData {
  username: string;
}

/** What stays assigned to a user after the deletion. */
export interface UserDeletionSummary {
  companies: number;
  open_reminders: number;
  unattended_reminders: number;
}

export type UserSortField = 'username' | 'email' | 'role';

/** Empty string = no filter. */
export interface UserFilters {
  search: string;
  administrator: '' | 'true' | 'false';
}

export interface UserListQuery extends UserFilters {
  page: number;
  page_size: number;
  sort: UserSortField;
  direction: SortDirection;
}

export const EMPTY_USER_FILTERS: UserFilters = { search: '', administrator: '' };

export const DEFAULT_USER_QUERY: UserListQuery = {
  ...EMPTY_USER_FILTERS,
  page: 1,
  page_size: 100,
  sort: 'username',
  direction: 'asc',
};

export interface PermissionLabel {
  value: Permission;
  /** Used in the form. */
  label: string;
  /** Used in the list. */
  short: string;
}

/** SPEC 3.2 */
export const PERMISSION_LABELS: readonly PermissionLabel[] = [
  { value: Permission.ReadAll, label: 'users.perms.read_all', short: 'users.perms.read_all_short' },
  { value: Permission.EditAll, label: 'users.perms.edit_all', short: 'users.perms.edit_all_short' },
  {
    value: Permission.ExportCsv,
    label: 'users.perms.export_csv',
    short: 'users.perms.export_csv_short',
  },
];

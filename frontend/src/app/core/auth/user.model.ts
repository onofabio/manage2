export type Locale = 'it' | 'en';

/** Items of the menu that the administrators can rename (FR-96). */
export type MenuSection = 'companies' | 'contacts' | 'proposals';
/** Names chosen by the administrators; '' = standard name. */
export type MenuLabels = Record<MenuSection, string>;

export interface User {
  id: number;
  username: string;
  email: string;
  is_administrator: boolean;
  is_superadmin: boolean;
  perms: number;
  locale: Locale;
  menu_labels?: MenuLabels;
}

/** SPEC section 3.2. Keep in sync with backend app/core/permissions.py. */
export enum Permission {
  ReadAll = 1,
  EditAll = 2,
  ExportCsv = 8,
}

export function hasPermission(user: User | null, permission: Permission): boolean {
  return !!user && (user.is_administrator || (user.perms & permission) !== 0);
}

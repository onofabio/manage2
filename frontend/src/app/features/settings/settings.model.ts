import { MenuLabels } from '../../core/auth/user.model';

export interface GeneralSettings {
  only_admin_can_delete: boolean;
  menu_labels: MenuLabels;
  report_recipients: string[];
}

export type ServerKind = 'mail' | 'pec';

/** `ssl` belongs to the ordinary email only, `from_email` to the certified one (PEC). */
export interface ServerSettings {
  host: string;
  port: number | null;
  username: string;
  has_password: boolean;
  ssl?: boolean;
  from_email?: string;
}

/** `password`: null = unchanged, '' = removed. */
export type ServerData = Omit<ServerSettings, 'has_password'> & { password: string | null };

export type MessageKind = 'proposals' | 'invoices';

export interface MessageSettings {
  from_name: string;
  from_email: string;
  subject_it: string;
  body_it: string;
  subject_en: string;
  body_en: string;
  /** Proposals only. */
  mode?: 'GENERATED' | 'FROM_FILE';
}

export const COLOUR_AREAS = ['header1', 'header2', 'items', 'footer'] as const;
export type ColourArea = (typeof COLOUR_AREAS)[number];
export type LayoutColours = Record<`${ColourArea}_${'bg' | 'fg'}`, string>;

export interface LayoutData {
  colours: LayoutColours;
  footer_text: string;
}

export interface LayoutSettings extends LayoutData {
  default_colours: LayoutColours;
  has_logo: boolean;
  /** Uploaded in this page, so it can be removed; otherwise it is the one of the legacy app. */
  own_logo: boolean;
}

export interface Settings {
  general: GeneralSettings;
  mail: ServerSettings;
  pec: ServerSettings;
  proposals: MessageSettings;
  invoices: MessageSettings;
  layout: LayoutSettings;
}

/** FR-98, with the size of the name in the database. */
export const LOOKUP_TABLES = [
  { id: 'legal-statuses', key: 'legal_statuses', max: 30 },
  { id: 'referrers', key: 'referrers', max: 100 },
  { id: 'note-types', key: 'note_types', max: 50 },
  { id: 'reminder-types', key: 'reminder_types', max: 50 },
  { id: 'products', key: 'products', max: 20 },
] as const;
export type LookupTable = (typeof LOOKUP_TABLES)[number];

export interface LookupData {
  /** The code, for the products. */
  name: string;
  /** Products only. */
  description: string;
}

export interface LookupItem extends LookupData {
  id: number;
  usage: number;
  can_delete: boolean;
}

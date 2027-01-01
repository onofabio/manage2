/** FR-21: exportable fields, in the order of the columns (backend: ExportField). */
export interface ExportGroup {
  /** Translation key of the group. */
  label: string;
  fields: readonly string[];
}

export const EXPORT_GROUPS: readonly ExportGroup[] = [
  {
    label: 'companies.export.groups.company',
    fields: [
      'company',
      'contact',
      'legal_status',
      'type',
      'active',
      'status',
      'priority',
      'assigned_users',
      'referrer',
      'vat',
      'cf',
      'employees',
      'revenue',
    ],
  },
  {
    label: 'companies.form.sections.legal_address',
    fields: ['address', 'zip', 'city', 'province', 'nation'],
  },
  {
    label: 'companies.form.sections.operational_address',
    fields: [
      'address_operational',
      'zip_operational',
      'city_operational',
      'province_operational',
      'nation_operational',
    ],
  },
  {
    label: 'companies.export.groups.channels',
    fields: [
      'telephone',
      'fax',
      'email',
      'pec',
      'url',
      'telephone_operational',
      'fax_operational',
      'email_operational',
      'pec_operational',
    ],
  },
  {
    label: 'companies.form.sections.key_contact',
    fields: [
      'contact_title',
      'contact_first_name',
      'contact_last_name',
      'contact_role',
      'contact_email',
      'contact_phone',
      'contact_opt_out',
    ],
  },
  {
    label: 'companies.export.groups.other',
    fields: [
      'notes',
      'insert_datetime',
      'last_update_datetime',
      'proposal_count',
      'note_count',
      'reminder_count',
    ],
  },
];

export const ALL_FIELDS: readonly string[] = EXPORT_GROUPS.flatMap((group) => group.fields);

/** What the list shows. */
export const DEFAULT_FIELDS: readonly string[] = [
  'company',
  'contact',
  'status',
  'assigned_users',
  'city',
  'province',
  'nation',
  'insert_datetime',
  'proposal_count',
  'note_count',
  'reminder_count',
];

const OWN_LABELS = new Set([
  'contact_opt_out',
  'last_update_datetime',
  'proposal_count',
  'note_count',
  'reminder_count',
]);

export function fieldLabel(field: string): string {
  if (OWN_LABELS.has(field)) {
    return `companies.export.fields.${field}`;
  }
  if (field === 'contact_email') {
    return 'companies.fields.email';
  }
  return `companies.fields.${field.replace(/_operational$/, '')}`;
}

/** Fields that bring the opt-out of the key contact along (FR-35). */
export const NEEDS_OPT_OUT: readonly string[] = ['contact_email', 'contact_phone'];

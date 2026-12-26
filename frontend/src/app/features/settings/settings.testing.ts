import { Settings } from './settings.model';

const COLOURS = {
  header1_bg: '#009fe3',
  header1_fg: '#ffffff',
  header2_bg: '#a1daf9',
  header2_fg: '#000000',
  items_bg: '#d4edfc',
  items_fg: '#281dd8',
  footer_bg: '#009fe3',
  footer_fg: '#ffffff',
};

const MESSAGE = {
  from_name: '313 Group',
  from_email: 'info@example.com',
  subject_it: 'Oggetto',
  body_it: '<p style="color:red">Buongiorno,</p>\r\n',
  subject_en: 'Subject',
  body_en: '<p>Hello,</p>\r\n',
};

/** Test data of the settings page. */
export const SETTINGS: Settings = {
  general: {
    only_admin_can_delete: true,
    menu_labels: { companies: '', contacts: '', proposals: '' },
    report_recipients: ['a@example.com', 'b@example.com'],
  },
  mail: { host: 'localhost', port: 25, username: '', ssl: false, has_password: true },
  pec: {
    host: 'smtp.example.com',
    port: 465,
    username: 'pec',
    from_email: 'pec@example.com',
    has_password: false,
  },
  proposals: { ...MESSAGE, mode: 'FROM_FILE' },
  invoices: MESSAGE,
  layout: {
    colours: COLOURS,
    default_colours: { ...COLOURS, header1_bg: '#1f52a0' },
    footer_text: '313 Group srl',
    has_logo: true,
    own_logo: true,
  },
};

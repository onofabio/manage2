import { IconName } from '../../shared/icon/icon';

/** FR-04: quick links shown on the login page. */
export interface QuickLink {
  label: string;
  url: string;
  icon: IconName;
}

export const QUICK_LINKS: readonly QuickLink[] = [
  { label: 'Gmail', url: 'https://mail.google.com/mail/', icon: 'mail' },
  { label: 'Calendar', url: 'https://calendar.google.com/calendar/', icon: 'calendar' },
  { label: 'Drive', url: 'https://drive.google.com/', icon: 'drive' },
  { label: 'Meet', url: 'https://meet.google.com/', icon: 'video' },
  { label: 'Office on Top', url: 'https://www.officeontop.it/', icon: 'briefcase' },
];

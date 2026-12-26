import { Routes } from '@angular/router';

import { CompanyContacts } from './company-contacts/company-contacts';
import { CompanyDetail } from './company-detail/company-detail';
import { COMPANY_TABS } from './company-detail/company-tabs';
import { CompanyGeneral } from './company-general/company-general';
import { CompanyList } from './company-list/company-list';
import { CompanyNotes } from './company-notes/company-notes';
import { CompanyProposals } from './company-proposals/company-proposals';
import { CompanyRelated } from './company-related/company-related';
import { CompanyReminders } from './company-reminders/company-reminders';

/** Tabs of related entities that are already built (FR-14). */
const builtTabs: Routes = [
  { path: 'contacts', component: CompanyContacts },
  { path: 'notes', component: CompanyNotes },
  { path: 'reminders', component: CompanyReminders },
  { path: 'proposals', component: CompanyProposals },
];

/** The other related-entity tabs are placeholders until their feature is built. */
const placeholderTabs: Routes = COMPANY_TABS.filter(
  (tab) => tab.count && !builtTabs.some((route) => route.path === tab.path),
).map((tab) => ({
  path: tab.path,
  component: CompanyRelated,
  data: { entity: tab.count, label: tab.label },
}));

export const routes: Routes = [
  { path: '', component: CompanyList },
  {
    path: 'new',
    component: CompanyDetail,
    children: [{ path: '', component: CompanyGeneral }],
  },
  {
    path: ':id',
    component: CompanyDetail,
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'general' },
      { path: 'general', component: CompanyGeneral },
      ...builtTabs,
      ...placeholderTabs,
    ],
  },
];

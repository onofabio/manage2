import { Routes } from '@angular/router';

import { CompanyAttachments } from './company-attachments/company-attachments';
import { CompanyContacts } from './company-contacts/company-contacts';
import { CompanyDetail } from './company-detail/company-detail';
import { CompanyGeneral } from './company-general/company-general';
import { CompanyList } from './company-list/company-list';
import { CompanyNotes } from './company-notes/company-notes';
import { CompanyProposals } from './company-proposals/company-proposals';
import { CompanyReminders } from './company-reminders/company-reminders';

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
      { path: 'contacts', component: CompanyContacts },
      { path: 'notes', component: CompanyNotes },
      { path: 'reminders', component: CompanyReminders },
      { path: 'proposals', component: CompanyProposals },
      { path: 'attachments', component: CompanyAttachments },
    ],
  },
];

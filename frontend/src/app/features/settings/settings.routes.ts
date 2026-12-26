import { Routes } from '@angular/router';

import { EmailSettings } from './email-settings/email-settings';
import { GeneralSettingsForm } from './general-settings/general-settings';
import { LayoutSettingsForm } from './layout-settings/layout-settings';
import { LookupTables } from './lookup-tables/lookup-tables';
import { MessageSettingsForm } from './message-settings/message-settings';
import { SettingsPage } from './settings-page/settings-page';

export const routes: Routes = [
  {
    path: '',
    component: SettingsPage,
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'general' },
      { path: 'general', component: GeneralSettingsForm },
      { path: 'email', component: EmailSettings },
      { path: 'proposals', component: MessageSettingsForm, data: { kind: 'proposals' } },
      { path: 'invoices', component: MessageSettingsForm, data: { kind: 'invoices' } },
      { path: 'layout', component: LayoutSettingsForm },
      { path: 'tables', component: LookupTables },
    ],
  },
];

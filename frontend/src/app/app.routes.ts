import { Routes } from '@angular/router';

import { adminGuard, authGuard } from './core/auth/auth.guard';
import { Shell } from './core/layout/shell';
import { Login } from './features/auth/login/login';

export const routes: Routes = [
  { path: 'login', component: Login },
  {
    path: '',
    component: Shell,
    canActivate: [authGuard],
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'companies' },
      {
        path: 'companies',
        loadChildren: () => import('./features/companies/companies.routes').then((m) => m.routes),
      },
      {
        path: 'contacts',
        loadChildren: () => import('./features/contacts/contacts.routes').then((m) => m.routes),
      },
      {
        path: 'proposals',
        loadChildren: () => import('./features/proposals/proposals.routes').then((m) => m.routes),
      },
      {
        path: 'settings',
        canActivate: [adminGuard],
        loadChildren: () => import('./features/settings/settings.routes').then((m) => m.routes),
      },
      {
        path: 'users',
        canActivate: [adminGuard],
        loadChildren: () => import('./features/users/users.routes').then((m) => m.routes),
      },
    ],
  },
  { path: '**', redirectTo: '' },
];

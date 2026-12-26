import { Routes } from '@angular/router';

import { PagePlaceholder } from '../../shared/page-placeholder/page-placeholder';

export const routes: Routes = [
  { path: '', component: PagePlaceholder, data: { title: 'nav.proposals' } },
];

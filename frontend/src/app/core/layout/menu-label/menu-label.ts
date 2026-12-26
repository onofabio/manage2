import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

import { AuthService } from '../../auth/auth.service';
import { MenuSection } from '../../auth/user.model';

/** FR-96: name of a section, as chosen by the administrators or else the standard one. */
@Component({
  selector: 'app-menu-label',
  imports: [TranslatePipe],
  template: `{{ custom() || ('nav.' + section() | translate) }}`,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MenuLabel {
  private readonly auth = inject(AuthService);
  readonly section = input.required<MenuSection>();
  protected readonly custom = computed(() => this.auth.user()?.menu_labels?.[this.section()]);
}

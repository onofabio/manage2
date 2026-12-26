import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

/** Temporary page for modules not implemented yet. Title key comes from route data. */
@Component({
  selector: 'app-page-placeholder',
  imports: [TranslatePipe],
  template: `
    <h1 class="mb-4 text-2xl font-semibold">{{ title() | translate }}</h1>
    <div role="alert" class="alert">
      <span>{{ 'common.coming_soon' | translate }}</span>
    </div>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PagePlaceholder {
  readonly title = input.required<string>();
}

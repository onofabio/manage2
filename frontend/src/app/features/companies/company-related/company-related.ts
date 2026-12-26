import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

import { CompanyContext } from '../company-detail/company-context';
import { CompanyCounts } from '../company.model';

/**
 * Placeholder for a related entity of the company page (FR-14). Replaced, tab by tab, by
 * the real list of contacts, notes, reminders, proposals and attachments.
 */
@Component({
  selector: 'app-company-related',
  imports: [TranslatePipe],
  template: `
    <div class="flex flex-col items-center gap-2 py-10 text-center">
      <p class="text-secondary text-lg font-semibold">{{ label() | translate }}</p>
      <p class="text-base-content/70">
        {{ 'companies.detail.related_count' | translate: { count: count() } }}
      </p>
      <p class="text-base-content/60 text-sm">{{ 'common.coming_soon' | translate }}</p>
    </div>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyRelated {
  private readonly context = inject(CompanyContext);

  /** From route data. */
  readonly entity = input.required<keyof CompanyCounts>();
  readonly label = input.required<string>();

  protected readonly count = computed(() => this.context.company()?.counts[this.entity()] ?? 0);
}

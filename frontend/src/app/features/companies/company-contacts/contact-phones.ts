import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

import { TelHrefPipe } from '../../../shared/phone';
import { CompanyContact } from '../company.model';

/** Phone (or office phone when it is missing) and mobile of a contact, one per line. */
@Component({
  selector: 'app-contact-phones',
  imports: [TranslatePipe, TelHrefPipe],
  template: `@for (entry of numbers(); track entry.label) {
    <div>
      <span class="text-base-content/70 text-xs">{{ entry.label | translate }}</span>&ngsp;
      @if (entry.number | telHref; as href) {
        <a
          class="link link-hover link-primary link-touch"
          [href]="href"
          (click)="$event.stopPropagation()"
          >{{ entry.number }}</a
        >
      } @else {
        {{ entry.number }}
      }
    </div>
  }`,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ContactPhones {
  readonly contact = input.required<CompanyContact>();

  protected readonly numbers = computed(() => {
    const contact = this.contact();
    return [
      { label: 'contacts.phone_short', number: contact.phone || contact.office_phone },
      { label: 'contacts.mobile_short', number: contact.mobile },
    ].filter((entry) => entry.number);
  });
}

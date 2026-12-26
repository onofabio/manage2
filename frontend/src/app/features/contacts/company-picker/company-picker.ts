import { ChangeDetectionStrategy, Component, inject, input, model, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, debounceTime, of, switchMap } from 'rxjs';

import { Icon } from '../../../shared/icon/icon';
import { ContactCompany } from '../contact.model';
import { ContactsService } from '../contacts.service';

/**
 * Company of a contact (FR-31): the chosen one, or a search box with the matching companies.
 * The results are part of the page flow, not a floating menu, so a modal never cuts them off.
 */
@Component({
  selector: 'app-company-picker',
  imports: [TranslatePipe, Icon],
  templateUrl: './company-picker.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyPicker {
  private readonly contacts = inject(ContactsService);

  readonly company = model<ContactCompany | null>(null);
  readonly disabled = input(false);
  readonly invalid = input(false);

  /** Text of the search box; null = results closed. */
  protected readonly search = signal<string | null>(null);
  /** null = still loading. */
  protected readonly results = toSignal(
    toObservable(this.search).pipe(
      debounceTime(250),
      switchMap((search) =>
        search === null
          ? of(null)
          : this.contacts
              .companyOptions(search.trim())
              .pipe(catchError(() => of<ContactCompany[]>([]))),
      ),
    ),
    { initialValue: null },
  );

  protected open(value: string): void {
    this.search.set(value);
  }

  protected choose(company: ContactCompany): void {
    this.company.set(company);
    this.search.set(null);
  }

  /** Enter in the search box picks the first result instead of submitting the form. */
  protected onEnter(event: Event): void {
    event.preventDefault();
    const first = this.results()?.[0];
    if (this.search() !== null && first) {
      this.choose(first);
    }
  }
}

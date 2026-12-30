import { ChangeDetectionStrategy, Component, inject, linkedSignal, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, distinctUntilChanged, filter, map, of, switchMap, tap } from 'rxjs';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { CompanyContext } from '../company-detail/company-context';
import { CompaniesService } from '../companies.service';
import { CompanyContact } from '../company.model';
import { ContactForm } from './contact-form';
import { ContactPhones } from './contact-phones';

/** FR-14 "Contatti" tab: the contacts of the company, key contact first. */
@Component({
  selector: 'app-company-contacts',
  imports: [TranslatePipe, ContactForm, ContactPhones, DeleteDialog, Icon],
  templateUrl: './company-contacts.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyContacts {
  private readonly companies = inject(CompaniesService);
  protected readonly context = inject(CompanyContext);

  protected readonly loading = signal(true);
  protected readonly error = signal(false);

  private readonly loaded = toSignal(
    toObservable(this.context.company).pipe(
      map((company) => company?.id),
      filter((id): id is number => id !== undefined),
      distinctUntilChanged(),
      tap(() => {
        this.loading.set(true);
        this.error.set(false);
      }),
      switchMap((id) =>
        this.companies.contacts(id).pipe(
          catchError(() => {
            this.error.set(true);
            return of<CompanyContact[]>([]);
          }),
        ),
      ),
      tap(() => this.loading.set(false)),
    ),
    { initialValue: [] as CompanyContact[] },
  );
  /** Loaded list, updated in place after a save or a delete. */
  protected readonly contacts = linkedSignal(() => this.loaded());

  /** Contact in the modal: undefined = closed, null = new contact. */
  protected readonly editing = signal<CompanyContact | null | undefined>(undefined);

  /** Contact waiting for the delete confirmation. */
  protected readonly deleting = signal<CompanyContact | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal(false);

  protected vcardUrl(contactId: number): string {
    return this.companies.contactVcardUrl(contactId);
  }

  protected onSaved(saved: CompanyContact): void {
    const list = this.contacts();
    if (list.some((c) => c.id === saved.id)) {
      this.contacts.set(list.map((c) => (c.id === saved.id ? saved : c)));
      if (saved.key_contact) {
        this.context.refreshKeyContact(saved);
      }
    } else {
      this.contacts.set([...list, saved]);
      this.context.addToCount('contacts', 1);
    }
    this.editing.set(undefined);
  }

  protected askDelete(contact: CompanyContact): void {
    this.deleteError.set(false);
    this.deleting.set(contact);
  }

  protected confirmDelete(): void {
    const contact = this.deleting();
    if (!contact || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(false);
    this.companies.deleteContact(contact.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.contacts.update((list) => list.filter((c) => c.id !== contact.id));
        this.context.addToCount('contacts', -1);
        if (contact.key_contact) {
          this.context.clearKeyContact();
        }
        this.deleting.set(null);
      },
      error: () => {
        this.deleteBusy.set(false);
        this.deleteError.set(true);
      },
    });
  }

  protected fullName(contact: CompanyContact): string {
    return [contact.title, contact.first_name, contact.last_name].filter((part) => part).join(' ');
  }
}

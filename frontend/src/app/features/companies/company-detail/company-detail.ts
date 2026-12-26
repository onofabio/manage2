import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, effect, inject, input, signal } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { CompaniesService } from '../companies.service';
import { CompanyDeletionSummary, KNOWN_STATUSES } from '../company.model';
import { CompanyContext } from './company-context';
import { COMPANY_TABS } from './company-tabs';

/** FR-14: company page with a header and one tab per related entity. */
@Component({
  selector: 'app-company-detail',
  imports: [RouterLink, RouterLinkActive, RouterOutlet, TranslatePipe, DeleteDialog, Icon],
  templateUrl: './company-detail.html',
  providers: [CompanyContext],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyDetail {
  private readonly companies = inject(CompaniesService);
  private readonly router = inject(Router);
  protected readonly context = inject(CompanyContext);

  /** Route parameter; absent on /companies/new. */
  readonly id = input<string>();

  protected readonly tabs = COMPANY_TABS;
  protected readonly knownStatuses = KNOWN_STATUSES;
  protected readonly loading = signal(false);
  protected readonly notFound = signal(false);
  protected readonly error = signal(false);

  /** Entities listed in the delete confirmation, in the order of the tabs. */
  protected readonly deletedEntities = [
    'contacts',
    'notes',
    'reminders',
    'proposals',
    'attachments',
  ] as const;
  protected readonly deleting = signal(false);
  protected readonly deleteSummary = signal<CompanyDeletionSummary | null>(null);
  protected readonly deleteBusy = signal(false);
  protected readonly deleteError = signal<'load' | 'delete' | null>(null);

  constructor() {
    effect(() => {
      const id = Number(this.id());
      this.notFound.set(false);
      this.error.set(false);
      if (!id) {
        this.context.set(null);
        return;
      }
      if (this.context.company()?.id === id) {
        return; // just created: the form already set it
      }
      this.loading.set(true);
      this.companies.get(id).subscribe({
        next: (company) => {
          this.context.set(company);
          this.loading.set(false);
        },
        error: (err: unknown) => {
          this.loading.set(false);
          if (err instanceof HttpErrorResponse && err.status === 404) {
            this.notFound.set(true);
          } else {
            this.error.set(true);
          }
        },
      });
    });
  }

  /** FR-19: the confirmation says what goes away with the company, so it is loaded first. */
  protected askDelete(): void {
    const company = this.context.company();
    if (!company) {
      return;
    }
    this.deleteError.set(null);
    this.deleteSummary.set(null);
    this.deleting.set(true);
    this.companies.deletionSummary(company.id).subscribe({
      next: (summary) => this.deleteSummary.set(summary),
      error: () => this.deleteError.set('load'),
    });
  }

  protected confirmDelete(): void {
    const company = this.context.company();
    if (!company || !this.deleteSummary() || this.deleteBusy()) {
      return;
    }
    this.deleteBusy.set(true);
    this.deleteError.set(null);
    this.companies.delete(company.id).subscribe({
      next: () => {
        this.deleteBusy.set(false);
        this.deleting.set(false);
        void this.router.navigate(['/companies'], { state: { deletedCompany: company.company } });
      },
      error: () => {
        this.deleteBusy.set(false);
        this.deleteError.set('delete');
      },
    });
  }
}

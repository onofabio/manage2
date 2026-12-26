import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  linkedSignal,
  signal,
} from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, distinctUntilChanged, filter, map, of, switchMap, tap } from 'rxjs';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { CompanyContext } from '../company-detail/company-context';
import { CompaniesService } from '../companies.service';
import { CompanyProposal } from '../company.model';
import { ProposalForm } from './proposal-form';
import { EurPipe, fromCents, toCents } from './proposal-money';

/** `proposal.invoice` is VARCHAR(10) (backend INVOICE_NUMBER_MAX). */
export const INVOICE_NUMBER_MAX = 10;

/** FR-41: the only step allowed from each status. */
export const NEXT_STATUS: Readonly<Record<string, 'order' | 'invoice'>> = {
  proposal: 'order',
  order: 'invoice',
};

type ActionError = 'invalid_status_transition' | 'not_invoiced' | 'forbidden' | 'generic';

/** Status change waiting for confirmation (FR-41). */
interface StatusChange {
  proposal: CompanyProposal;
  next: 'order' | 'invoice';
}

/**
 * FR-14 "Preventivi e ordini" tab (FR-40, FR-41, FR-42): the proposals of the company,
 * newest first, with their total and the steps of the lifecycle.
 */
@Component({
  selector: 'app-company-proposals',
  imports: [
    TranslatePipe,
    DatePipe,
    ReactiveFormsModule,
    DeleteDialog,
    Icon,
    ProposalForm,
    EurPipe,
  ],
  templateUrl: './company-proposals.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompanyProposals {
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
        this.companies.proposals(id).pipe(
          catchError(() => {
            this.error.set(true);
            return of<CompanyProposal[]>([]);
          }),
        ),
      ),
      tap(() => this.loading.set(false)),
    ),
    { initialValue: [] as CompanyProposal[] },
  );
  /** Loaded list, updated in place after a save, a status change or a delete. */
  protected readonly proposals = linkedSignal(() => this.loaded());

  /** Sum of the totals of the tab, as in the legacy list. */
  protected readonly grandTotal = computed(() =>
    fromCents(this.proposals().reduce((sum, p) => sum + (toCents(p.total) ?? 0), 0)),
  );

  /** Proposal in the modal: undefined = closed, null = new proposal. */
  protected readonly editing = signal<CompanyProposal | null | undefined>(undefined);

  protected readonly changing = signal<StatusChange | null>(null);
  /** Invoice number, typed when invoicing (FR-42) or later on an invoice. */
  protected readonly invoiceNumber = new FormControl('', {
    nonNullable: true,
    validators: [Validators.maxLength(INVOICE_NUMBER_MAX)],
  });
  protected readonly invoicing = signal<CompanyProposal | null>(null);
  protected readonly deleting = signal<CompanyProposal | null>(null);
  protected readonly busy = signal(false);
  protected readonly actionError = signal<ActionError | null>(null);

  protected readonly invoiceMax = INVOICE_NUMBER_MAX;
  protected readonly next = (proposal: CompanyProposal) => NEXT_STATUS[proposal.status];
  protected pdfUrl(proposal: CompanyProposal): string {
    return this.companies.proposalPdfUrl(this.context.company()!.id, proposal.id);
  }

  protected onSaved(saved: CompanyProposal): void {
    const isNew = !this.proposals().some((p) => p.id === saved.id);
    if (isNew) {
      this.proposals.update((list) => [saved, ...list]);
      this.context.addToCount('proposals', 1);
    } else {
      this.replace(saved);
    }
    this.editing.set(undefined);
  }

  protected askStatus(proposal: CompanyProposal): void {
    const next = NEXT_STATUS[proposal.status];
    if (next) {
      this.invoiceNumber.reset(proposal.invoice);
      this.actionError.set(null);
      this.changing.set({ proposal, next });
    }
  }

  /** FR-41 / AC-41: the step happens only after this confirmation. */
  protected confirmStatus(): void {
    const change = this.changing();
    const company = this.context.company();
    if (!change || !company || this.busy() || this.invoiceNumber.invalid) {
      return;
    }
    const invoice = change.next === 'invoice' ? this.invoiceNumber.value.trim() : undefined;
    this.run(
      this.companies.changeProposalStatus(company.id, change.proposal.id, change.next, invoice),
      () => this.changing.set(null),
    );
  }

  protected askInvoice(proposal: CompanyProposal): void {
    this.invoiceNumber.reset(proposal.invoice);
    this.actionError.set(null);
    this.invoicing.set(proposal);
  }

  /** FR-42: set or change the number of an invoice. */
  protected confirmInvoice(): void {
    const proposal = this.invoicing();
    const company = this.context.company();
    if (!proposal || !company || this.busy() || this.invoiceNumber.invalid) {
      return;
    }
    this.run(
      this.companies.setProposalInvoice(company.id, proposal.id, this.invoiceNumber.value.trim()),
      () => this.invoicing.set(null),
    );
  }

  protected askDelete(proposal: CompanyProposal): void {
    this.actionError.set(null);
    this.deleting.set(proposal);
  }

  protected confirmDelete(): void {
    const proposal = this.deleting();
    const company = this.context.company();
    if (!proposal || !company || this.busy()) {
      return;
    }
    this.busy.set(true);
    this.actionError.set(null);
    this.companies.deleteProposal(company.id, proposal.id).subscribe({
      next: () => {
        this.busy.set(false);
        this.proposals.update((list) => list.filter((p) => p.id !== proposal.id));
        this.context.addToCount('proposals', -1);
        this.deleting.set(null);
      },
      error: (err: unknown) => this.fail(err),
    });
  }

  protected cancelDialogs(): void {
    this.changing.set(null);
    this.invoicing.set(null);
    this.deleting.set(null);
    this.actionError.set(null);
  }

  private run(
    request: ReturnType<CompaniesService['setProposalInvoice']>,
    close: () => void,
  ): void {
    this.busy.set(true);
    this.actionError.set(null);
    request.subscribe({
      next: (saved) => {
        this.busy.set(false);
        this.replace(saved);
        close();
      },
      error: (err: unknown) => this.fail(err),
    });
  }

  private fail(err: unknown): void {
    this.busy.set(false);
    const response = err as HttpErrorResponse;
    const code = (response.error as { detail?: { code?: string } } | null)?.detail?.code;
    if (code === 'invalid_status_transition' || code === 'not_invoiced') {
      this.actionError.set(code);
    } else {
      this.actionError.set(response.status === 403 ? 'forbidden' : 'generic');
    }
  }

  private replace(saved: CompanyProposal): void {
    this.proposals.update((list) => list.map((p) => (p.id === saved.id ? saved : p)));
  }
}

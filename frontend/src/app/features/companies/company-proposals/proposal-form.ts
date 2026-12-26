import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import {
  AbstractControl,
  FormArray,
  FormControl,
  FormGroup,
  NonNullableFormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  Validators,
} from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, map, of, startWith } from 'rxjs';

import { Icon } from '../../../shared/icon/icon';
import { CompaniesService } from '../companies.service';
import { CompanyProposal, CompanyProposalData, ProposalProduct } from '../company.model';
import { AMOUNT_MAX_CENTS, EurPipe, fromCents, toCents } from './proposal-money';

/** Column limits of `proposalItems` (backend ITEM_CODE_MAX, ITEM_DESCRIPTION_MAX, ITEMS_MAX). */
export const ITEM_CODE_MAX = 20;
export const ITEM_DESCRIPTION_MAX = 255;
export const ITEMS_MAX = 100;
/** `proposal.description`, `paymentDetails` and `notes` are TEXT columns. */
export const PROPOSAL_TEXT_MAX = 65535;

type FormError = 'invalid' | 'proposal_locked' | 'forbidden' | 'generic';

type ItemGroup = FormGroup<{
  code: FormControl<string>;
  description: FormControl<string>;
  amount: FormControl<string>;
  discount: FormControl<string>;
}>;

function amountValidator(control: AbstractControl<string>): ValidationErrors | null {
  const text = String(control.value ?? '').trim();
  if (text === '') {
    return null;
  }
  const cents = toCents(text);
  return cents === null || cents > AMOUNT_MAX_CENTS ? { amount: true } : null;
}

/** The discount of an item is an amount in euro, not greater than the amount. */
function discountWithinAmount(group: AbstractControl): ValidationErrors | null {
  const amount = toCents(group.get('amount')?.value as string);
  const discount = toCents((group.get('discount')?.value as string) || '0');
  return amount !== null && discount !== null && discount > amount
    ? { discountExceeds: true }
    : null;
}

/**
 * FR-40: create, edit or view a proposal (GENERATED mode) in a modal. Used by the
 * "Preventivi e ordini" tab and by the proposal counter of the company list (FR-71).
 * Only a proposal in the "proposal" status can be changed (FR-41): the others are read-only.
 */
@Component({
  selector: 'app-proposal-form',
  imports: [ReactiveFormsModule, TranslatePipe, DatePipe, Icon, EurPipe],
  templateUrl: './proposal-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ProposalForm implements OnInit {
  private readonly companies = inject(CompaniesService);
  private readonly fb = inject(NonNullableFormBuilder);

  readonly companyId = input.required<number>();
  /** Shown in the title when the form is opened outside the company page. */
  readonly companyName = input('');
  /** The proposal to edit or view; null creates a new one. */
  readonly proposal = input<CompanyProposal | null>(null);
  /** No edit rights on the company (FR-AUTH-02). */
  readonly readonly = input(false);
  readonly saved = output<CompanyProposal>();
  readonly closed = output<void>();

  protected readonly textMax = PROPOSAL_TEXT_MAX;
  protected readonly codeMax = ITEM_CODE_MAX;
  protected readonly descriptionMax = ITEM_DESCRIPTION_MAX;
  protected readonly itemsMax = ITEMS_MAX;
  protected readonly saving = signal(false);
  protected readonly error = signal<FormError | null>(null);
  protected readonly products = toSignal(
    this.companies.proposalProducts().pipe(catchError(() => of<ProposalProduct[]>([]))),
    { initialValue: [] as ProposalProduct[] },
  );

  protected readonly form = this.fb.group({
    description: ['', Validators.maxLength(PROPOSAL_TEXT_MAX)],
    items: this.fb.array<ItemGroup>([]),
    payment_details: ['', Validators.maxLength(PROPOSAL_TEXT_MAX)],
    notes: ['', Validators.maxLength(PROPOSAL_TEXT_MAX)],
  });

  /** FR-41: editable only while new or in the "proposal" status, with edit rights. */
  protected readonly editable = computed(() => {
    const proposal = this.proposal();
    return !this.readonly() && (proposal === null || proposal.status === 'proposal');
  });

  /** Codes saved before that are no longer in the catalogue stay selectable. */
  protected readonly extraCodes = signal<readonly string[]>([]);

  /** Running totals, in cents: invalid amounts count as zero until they are fixed. */
  protected readonly totals = toSignal(
    this.form.controls.items.valueChanges.pipe(
      startWith(null),
      map(() => {
        let amount = 0;
        let discount = 0;
        for (const item of this.form.controls.items.getRawValue()) {
          amount += toCents(item.amount) ?? 0;
          discount += toCents(item.discount || '0') ?? 0;
        }
        return { amount, discount, total: amount - discount };
      }),
    ),
    { initialValue: { amount: 0, discount: 0, total: 0 } },
  );
  protected readonly fromCents = fromCents;

  protected pdfUrl(lang: 'it' | 'en'): string {
    return this.companies.proposalPdfUrl(this.companyId(), this.proposal()!.id, lang);
  }

  get items(): FormArray<ItemGroup> {
    return this.form.controls.items;
  }

  ngOnInit(): void {
    const proposal = this.proposal();
    this.form.patchValue({
      description: proposal?.description ?? '',
      payment_details: proposal?.payment_details ?? '',
      notes: proposal?.notes ?? '',
    });
    const items = proposal?.items.length
      ? proposal.items
      : [{ code: '', description: '', amount: '', discount: '' }];
    for (const item of items) {
      this.items.push(this.itemGroup(item.code, item.description, item.amount, item.discount));
    }
    this.extraCodes.set([...new Set(items.map((i) => i.code).filter(Boolean))]);
    if (!this.editable()) {
      this.form.disable();
    }
  }

  /** Saved codes that the catalogue does not have (yet) */
  protected missingCodes(): string[] {
    const known = new Set(this.products().map((p) => p.code));
    return this.extraCodes().filter((code) => !known.has(code));
  }

  protected addItem(): void {
    if (this.items.length < ITEMS_MAX) {
      this.items.push(this.itemGroup('', '', '', ''));
    }
  }

  protected removeItem(index: number): void {
    if (this.items.length > 1) {
      this.items.removeAt(index);
    }
  }

  /** Choosing a code fills the description of the row when it is still empty. */
  protected onCodeChange(index: number): void {
    const row = this.items.at(index);
    const product = this.products().find((p) => p.code === row.controls.code.value);
    if (product && !row.controls.description.value.trim()) {
      row.controls.description.setValue(product.description.slice(0, ITEM_DESCRIPTION_MAX));
    }
  }

  protected save(): void {
    if (this.saving() || !this.editable()) {
      return;
    }
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const value = this.form.getRawValue();
    const data: CompanyProposalData = {
      description: value.description,
      payment_details: value.payment_details,
      notes: value.notes,
      items: value.items.map((item) => ({
        code: item.code.slice(0, ITEM_CODE_MAX),
        description: item.description.trim(),
        amount: fromCents(toCents(item.amount) ?? 0),
        discount: fromCents(toCents(item.discount || '0') ?? 0),
      })),
    };
    const proposal = this.proposal();
    this.saving.set(true);
    this.error.set(null);
    const request = proposal
      ? this.companies.updateProposal(this.companyId(), proposal.id, data)
      : this.companies.createProposal(this.companyId(), data);
    request.subscribe({
      next: (result) => {
        this.saving.set(false);
        this.saved.emit(result);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const response = err as HttpErrorResponse;
        const code = (response.error as { detail?: { code?: string } } | null)?.detail?.code;
        if (response.status === 409 && code === 'proposal_locked') {
          this.error.set('proposal_locked');
        } else if (response.status === 422) {
          this.error.set('invalid');
        } else {
          this.error.set(response.status === 403 ? 'forbidden' : 'generic');
        }
      },
    });
  }

  private itemGroup(code: string, description: string, amount: string, discount: string) {
    return this.fb.group(
      {
        code: [code, Validators.maxLength(ITEM_CODE_MAX)],
        description: [
          description,
          [
            Validators.required,
            Validators.pattern(/\S/),
            Validators.maxLength(ITEM_DESCRIPTION_MAX),
          ],
        ],
        amount: [amount, [Validators.required, amountValidator]],
        discount: [discount, amountValidator],
      },
      { validators: discountWithinAmount },
    );
  }
}

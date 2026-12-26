import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  inject,
  input,
  output,
  viewChild,
} from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

let nextId = 0;

/**
 * NFR-16: the confirmation every deletion goes through. The parent shows it when the user asks to
 * delete and calls the API only on `confirmed`; the content says what is about to be deleted.
 * The focus starts on "cancel", so that a stray Enter never deletes anything.
 */
@Component({
  selector: 'app-delete-dialog',
  imports: [TranslatePipe],
  templateUrl: './delete-dialog.html',
  host: { '(document:keydown.escape)': 'cancel()' },
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DeleteDialog {
  /** Translated question, e.g. "Eliminare la nota?". */
  readonly heading = input.required<string>();
  /** Translated label of the button that deletes. */
  readonly action = input.required<string>();
  /** Deletion in progress: the dialog cannot be closed or confirmed again. */
  readonly busy = input(false);
  /** The dialog is still loading what it has to show: it can only be cancelled. */
  readonly disabled = input(false);
  /** Translated message of the last failed attempt. */
  readonly error = input<string | null>(null);

  readonly confirmed = output<void>();
  readonly cancelled = output<void>();

  protected readonly titleId = `delete-dialog-${nextId++}`;
  private readonly cancelButton = viewChild.required<ElementRef<HTMLButtonElement>>('cancelButton');

  constructor() {
    const opener = document.activeElement;
    afterNextRender(() => this.cancelButton().nativeElement.focus());
    inject(DestroyRef).onDestroy(() => {
      if (opener instanceof HTMLElement && opener.isConnected) {
        opener.focus();
      }
    });
  }

  protected cancel(): void {
    if (!this.busy()) {
      this.cancelled.emit();
    }
  }

  protected confirm(): void {
    if (!this.busy() && !this.disabled()) {
      this.confirmed.emit();
    }
  }
}

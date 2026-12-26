import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  SecurityContext,
  afterRenderEffect,
  inject,
  input,
  model,
  signal,
  viewChild,
} from '@angular/core';
import { DomSanitizer } from '@angular/platform-browser';
import { TranslatePipe } from '@ngx-translate/core';

import { Icon } from '../icon/icon';

type Command = 'bold' | 'italic' | 'insertUnorderedList' | 'insertOrderedList';

const LINK = /^(https?:\/\/|mailto:)\S+$/i;

/**
 * Small editor for the HTML of the email texts: bold, italic, lists and links, the same tags the
 * backend keeps (core/html_text.py). `value` changes only when the user writes, so a text that
 * nobody touches goes back exactly as it was.
 */
@Component({
  selector: 'app-html-editor',
  imports: [TranslatePipe, Icon],
  templateUrl: './html-editor.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class HtmlEditor {
  private readonly sanitizer = inject(DomSanitizer);

  readonly value = model.required<string>();
  /** Translated name of the field. */
  readonly label = input.required<string>();
  /** Translated error shown under the field. */
  readonly error = input<string | null>(null);

  protected readonly tools: { command: Command; label: string; text: string; style: string }[] = [
    { command: 'bold', label: 'editor.bold', text: 'B', style: 'font-bold' },
    { command: 'italic', label: 'editor.italic', text: 'I', style: 'italic' },
    { command: 'insertUnorderedList', label: 'editor.bullets', text: '•', style: '' },
    { command: 'insertOrderedList', label: 'editor.numbers', text: '1.', style: '' },
  ];
  /** Address of the link being added; null = the field is closed. */
  protected readonly link = signal<string | null>(null);
  protected readonly linkInvalid = signal(false);

  private readonly area = viewChild.required<ElementRef<HTMLElement>>('area');
  private written: string | null = null;
  private selection: Range | null = null;

  constructor() {
    afterRenderEffect(() => {
      const value = this.value();
      if (value !== this.written) {
        this.written = value;
        // Sanitized: the text may come from the legacy application.
        this.area().nativeElement.innerHTML =
          this.sanitizer.sanitize(SecurityContext.HTML, value) ?? '';
      }
    });
  }

  protected onInput(): void {
    this.written = this.area().nativeElement.innerHTML;
    this.value.set(this.written);
  }

  protected onFocus(): void {
    document.execCommand?.('defaultParagraphSeparator', false, 'p');
  }

  /** Only the text is pasted, without the formatting of the page it comes from. */
  protected onPaste(event: ClipboardEvent): void {
    event.preventDefault();
    this.run('insertText', event.clipboardData?.getData('text/plain') ?? '');
  }

  protected apply(command: Command): void {
    this.area().nativeElement.focus();
    this.run(command);
  }

  protected openLink(): void {
    const selection = document.getSelection();
    const range = selection?.rangeCount ? selection.getRangeAt(0) : null;
    this.selection =
      range && this.area().nativeElement.contains(range.commonAncestorContainer)
        ? range.cloneRange()
        : null;
    this.linkInvalid.set(false);
    this.link.set('https://');
  }

  protected addLink(event: Event): void {
    event.preventDefault(); // Enter must not send the form around the editor
    let url = (this.link() ?? '').trim();
    if (/^[^\s@/:]+@[^\s@/:]+$/.test(url)) {
      url = `mailto:${url}`;
    }
    if (!LINK.test(url) || /^https?:\/\/$/i.test(url)) {
      this.linkInvalid.set(true);
      return;
    }
    this.link.set(null);
    this.area().nativeElement.focus();
    const selection = document.getSelection();
    if (this.selection && selection) {
      selection.removeAllRanges();
      selection.addRange(this.selection);
    }
    if (!selection || selection.isCollapsed) {
      const text = document.createElement('a');
      text.href = url;
      text.textContent = url.replace(/^mailto:/i, '');
      this.run('insertHTML', text.outerHTML);
    } else {
      this.run('createLink', url);
    }
  }

  private run(command: string, value?: string): void {
    // Deprecated, but the only editing command every browser has, with its undo.
    document.execCommand(command, false, value);
    this.onInput();
  }
}

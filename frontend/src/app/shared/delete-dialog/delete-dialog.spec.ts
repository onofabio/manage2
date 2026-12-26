import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { DeleteDialog } from './delete-dialog';

describe('DeleteDialog', () => {
  async function render(inputs: Record<string, unknown> = {}) {
    TestBed.configureTestingModule({
      imports: [DeleteDialog],
      providers: [provideTranslateService()],
    });
    const fixture = TestBed.createComponent(DeleteDialog);
    fixture.componentRef.setInput('heading', 'Eliminare?');
    fixture.componentRef.setInput('action', 'Elimina');
    for (const [key, value] of Object.entries(inputs)) {
      fixture.componentRef.setInput(key, value);
    }
    const events: string[] = [];
    fixture.componentInstance.confirmed.subscribe(() => events.push('confirmed'));
    fixture.componentInstance.cancelled.subscribe(() => events.push('cancelled'));
    document.body.appendChild(fixture.nativeElement as HTMLElement);
    fixture.detectChanges();
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    return { el, events, button: (css: string) => el.querySelector<HTMLButtonElement>(css)! };
  }

  const escape = () => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));

  it('NFR-16: only the delete button confirms; the focus starts on cancel', async () => {
    const { events, button } = await render();
    expect(document.activeElement).toBe(button('.btn-ghost'));
    button('.btn-ghost').click();
    button('.modal-backdrop').click();
    escape();
    expect(events).toEqual(['cancelled', 'cancelled', 'cancelled']);
    button('.btn-error').click();
    expect(events.at(-1)).toBe('confirmed');
  });

  it('NFR-16: while deleting it can be neither confirmed again nor closed', async () => {
    const { events, button } = await render({ busy: true });
    expect(button('.btn-error').disabled).toBe(true);
    button('.btn-error').click();
    button('.modal-backdrop').click();
    escape();
    expect(events).toEqual([]);
  });

  it('NFR-16: it can only be cancelled until its content is ready', async () => {
    const { events, button } = await render({ disabled: true });
    button('.btn-error').click();
    button('.btn-ghost').click();
    expect(events).toEqual(['cancelled']);
  });
});

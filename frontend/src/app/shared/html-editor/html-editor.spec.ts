import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { HtmlEditor } from './html-editor';

describe('HtmlEditor', () => {
  function render(value: string) {
    TestBed.configureTestingModule({
      imports: [HtmlEditor],
      providers: [provideTranslateService()],
    });
    const fixture = TestBed.createComponent(HtmlEditor);
    fixture.componentRef.setInput('value', value);
    fixture.componentRef.setInput('label', 'Testo');
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    return { fixture, el, area: el.querySelector<HTMLElement>('[contenteditable]')! };
  }

  it('FR-92: never puts active content of the stored text in the page', () => {
    const { area } = render('<p>Ciao</p><img src=x onerror="alert(1)"><script>alert(1)</script>');
    expect(area.innerHTML).toContain('<p>Ciao</p>');
    expect(area.innerHTML).not.toContain('onerror');
    expect(area.innerHTML).not.toContain('script');
  });

  it('FR-92: the value changes only when the user writes', () => {
    const { fixture, area } = render('<p style="color:red">Ciao</p>');
    expect(fixture.componentInstance.value()).toBe('<p style="color:red">Ciao</p>');
    area.innerHTML = '<p>Salve</p>';
    area.dispatchEvent(new Event('input'));
    expect(fixture.componentInstance.value()).toBe('<p>Salve</p>');
  });

  it('FR-92: refuses a link that is not a web or email address', () => {
    const { fixture, el } = render('<p>Ciao</p>');
    el.querySelector<HTMLElement>('[data-icon=link]')!.click();
    fixture.detectChanges();
    const field = el.querySelector<HTMLInputElement>('input')!;
    field.value = 'javascript:alert(1)';
    field.dispatchEvent(new Event('input'));
    el.querySelector<HTMLElement>('.btn-primary')!.click();
    fixture.detectChanges();
    expect(el.querySelector('[role=alert]')?.textContent).toContain('editor.link_invalid');
  });
});

import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { UserPicker } from './user-picker';

describe('UserPicker', () => {
  function render(users: string[], available = ['anna', 'luca', 'marco'], disabled = false) {
    TestBed.configureTestingModule({
      imports: [UserPicker],
      providers: [provideTranslateService()],
    });
    const fixture = TestBed.createComponent(UserPicker);
    fixture.componentRef.setInput('label', 'Assegnato a');
    fixture.componentRef.setInput('users', users);
    fixture.componentRef.setInput('available', available);
    fixture.componentRef.setInput('disabled', disabled);
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;

  it('shows only the assigned users and offers the other active ones', () => {
    const fixture = render(['luca']);
    const root = el(fixture);
    expect([...root.querySelectorAll('[data-testid=assigned-user] .truncate')].length).toBe(1);
    expect(root.querySelector('[data-testid=assigned-user]')?.textContent).toContain('luca');
    expect(
      [...root.querySelectorAll('select option')].slice(1).map((o) => o.textContent?.trim()),
    ).toEqual(['anna', 'marco']);
  });

  it('adds and removes users, keeping the stored order', () => {
    const fixture = render(['luca']);
    const changes: (readonly string[])[] = [];
    fixture.componentInstance.users.subscribe((users) => changes.push(users));

    const select = el(fixture).querySelector('select')!;
    select.value = 'marco';
    select.dispatchEvent(new Event('change'));
    fixture.detectChanges();
    expect(fixture.componentInstance.users()).toEqual(['luca', 'marco']);
    expect(select.value).toBe('');

    el(fixture).querySelector<HTMLButtonElement>('[data-testid=assigned-user] button')!.click();
    fixture.detectChanges();
    expect(fixture.componentInstance.users()).toEqual(['marco']);
    expect(changes).toEqual([['luca', 'marco'], ['marco']]);
  });

  it('keeps assignees that are no longer users, marked as removed', () => {
    const fixture = render(['ex.utente', 'anna']);
    const chips = el(fixture).querySelectorAll('[data-testid=assigned-user]');
    expect(chips[0].classList).toContain('badge-warning');
    expect(chips[0].textContent).toContain('user_picker.removed');
    expect(chips[1].classList).toContain('badge-primary');
    // A removed user is never offered again.
    expect(
      [...el(fixture).querySelectorAll('select option')].map((o) => o.textContent?.trim()),
    ).not.toContain('ex.utente');
  });

  it('is read only when disabled', () => {
    const fixture = render(['anna'], ['anna', 'luca'], true);
    expect(el(fixture).querySelector('select')).toBeNull();
    expect(el(fixture).querySelector('[data-testid=assigned-user] button')).toBeNull();
  });

  it('says when nobody is assigned', () => {
    const fixture = render([]);
    expect(el(fixture).textContent).toContain('user_picker.none');
  });
});

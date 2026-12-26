import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { AuthService } from '../../../core/auth/auth.service';
import { Permission } from '../../../core/auth/user.model';
import { UserListItem } from '../user-admin.model';
import { UserList } from './user-list';

const ADMIN: UserListItem = {
  id: 1,
  username: 'admin',
  email: 'admin@example.com',
  is_administrator: true,
  is_superadmin: false,
  perms: 0,
  can_delete: false,
};
const LUCA: UserListItem = {
  ...ADMIN,
  id: 5,
  username: 'luca',
  email: '',
  is_administrator: false,
  perms: Permission.ReadAll,
  can_delete: true,
};

describe('UserList', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [UserList],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        { provide: AuthService, useValue: { user: () => ({ username: 'admin' }) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const expectList = () => http.expectOne((req) => req.url === '/api/v1/users');
  const answer = (items: UserListItem[], total = items.length) =>
    expectList().flush({ items, total, page: 1, page_size: 100 });

  async function render(items = [ADMIN, LUCA], total = items.length) {
    const fixture = TestBed.createComponent(UserList);
    fixture.detectChanges();
    answer(items, total);
    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };
    await settle();
    const el = fixture.nativeElement as HTMLElement;
    const click = (selector: string) => {
      el.querySelector<HTMLElement>(selector)!.click();
      fixture.detectChanges();
    };
    return { fixture, el, click, settle };
  }

  it('FR-97: lists role and permissions; your own account has no trash', async () => {
    const { el } = await render();
    const [admin, luca] = [...el.querySelectorAll('tbody tr')];
    expect(admin.textContent).toContain('users.roles.administrator');
    expect(admin.textContent).toContain('users.perms.all');
    expect(admin.querySelector('[data-icon=trash]')).toBeNull();
    expect(luca.textContent).toContain('users.perms.read_all_short');
    expect(luca.textContent).not.toContain('users.perms.edit_all_short');
    expect(luca.querySelector('[data-icon=trash]')).not.toBeNull();
    expect(luca.children.length).toBe(el.querySelectorAll('thead th').length);
  });

  it('FR-97: the role filter is sent and remembered', async () => {
    const { el, settle } = await render();
    const select = el.querySelector<HTMLSelectElement>('select[formcontrolname=administrator]')!;
    select.value = 'true';
    select.dispatchEvent(new Event('change'));
    await settle();
    const req = expectList();
    expect(req.request.params.get('administrator')).toBe('true');
    req.flush({ items: [ADMIN], total: 1, page: 1, page_size: 100 });
    const saved = JSON.parse(localStorage.getItem('manage2.users.list.admin')!);
    expect(saved.administrator).toBe('true');
  });

  it('NFR-16: cancelling the confirmation deletes nothing', async () => {
    const { el, click } = await render();
    click('tbody button.text-error');
    http.expectOne('/api/v1/users/5/deletion-summary').flush({
      companies: 0,
      open_reminders: 0,
      unattended_reminders: 0,
    });
    click('[role=alertdialog] .btn-ghost');
    expect(el.querySelector('[role=alertdialog]')).toBeNull();
    http.expectNone({ method: 'DELETE' });
  });

  it('NFR-16: deletes after showing what stays assigned to the user', async () => {
    const { el, fixture, click, settle } = await render();
    click('tbody button.text-error');
    const confirm = '[role=alertdialog] .btn-error';
    expect(el.querySelector<HTMLButtonElement>(confirm)!.disabled).toBe(true);
    http.expectOne('/api/v1/users/5/deletion-summary').flush({
      companies: 3,
      open_reminders: 2,
      unattended_reminders: 1,
    });
    fixture.detectChanges();
    const dialog = el.querySelector('[role=alertdialog]')!;
    for (const key of ['delete_companies', 'delete_reminders', 'delete_unattended']) {
      expect(dialog.textContent).toContain(`users.${key}`);
    }
    click(confirm);
    http
      .expectOne({ method: 'DELETE', url: '/api/v1/users/5' })
      .flush(null, { status: 500, statusText: 'Error' });
    await settle();
    expect(dialog.textContent).toContain('users.delete_error');
    click(confirm);
    http.expectOne({ method: 'DELETE', url: '/api/v1/users/5' }).flush(null);
    await settle();
    answer([ADMIN]);
    await settle();
    expect(el.querySelector('[role=alertdialog]')).toBeNull();
    expect(el.querySelector('[role=status]')?.textContent).toContain('users.deleted');
  });

  it('NFR-16: without the summary the deletion cannot be confirmed', async () => {
    const { el, fixture, click } = await render();
    click('tbody button.text-error');
    http
      .expectOne('/api/v1/users/5/deletion-summary')
      .flush(null, { status: 500, statusText: 'Error' });
    fixture.detectChanges();
    expect(el.querySelector('[role=alertdialog]')?.textContent).toContain(
      'users.delete_load_error',
    );
    expect(el.querySelector<HTMLButtonElement>('[role=alertdialog] .btn-error')!.disabled).toBe(
      true,
    );
  });

  it('FR-97: a click on the row opens the user', async () => {
    const { el, click } = await render();
    click('tbody tr:nth-child(2)');
    expect(el.querySelector<HTMLInputElement>('#user-username')?.value).toBe('luca');
    expect(el.querySelector('[role=alertdialog]')).toBeNull();
  });
});

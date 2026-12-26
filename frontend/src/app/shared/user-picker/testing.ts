/** Test helpers for the "Assegnato a" field rendered by `app-user-picker`. */

/** Assigned usernames shown as chips, with " (removed)" after the removed ones. */
export function assignedChips(root: HTMLElement): string[] {
  return [...root.querySelectorAll<HTMLElement>('app-user-picker [data-testid=assigned-user]')].map(
    (chip) => {
      const name = chip.querySelector('.truncate')?.textContent?.trim() ?? '';
      return chip.classList.contains('badge-warning') ? `${name} (removed)` : name;
    },
  );
}

/** Usernames offered by the "add user" menu. */
export function addableUsers(root: HTMLElement): string[] {
  const select = root.querySelector<HTMLSelectElement>('app-user-picker select');
  return select ? [...select.options].slice(1).map((o) => o.value) : [];
}

export function addUser(root: HTMLElement, username: string): void {
  const select = root.querySelector<HTMLSelectElement>('app-user-picker select')!;
  select.value = username;
  select.dispatchEvent(new Event('change'));
}

export function removeUser(root: HTMLElement, username: string): void {
  const chip = [
    ...root.querySelectorAll<HTMLElement>('app-user-picker [data-testid=assigned-user]'),
  ].find((c) => c.querySelector('.truncate')?.textContent?.trim() === username)!;
  chip.querySelector<HTMLButtonElement>('button')!.click();
}

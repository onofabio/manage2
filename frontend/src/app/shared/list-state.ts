/**
 * Filters, sorting and page size of a list, remembered per user in this browser (FR-12, FR-30).
 * Only known keys of the right type are restored; the page always starts from 1.
 */
export function loadSavedQuery<T extends { page: number }>(
  list: string,
  username: string | undefined,
  defaults: T,
): T {
  if (!username) {
    return { ...defaults };
  }
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey(list, username)) ?? '{}') as Record<
      string,
      unknown
    >;
    const query: Record<string, unknown> = { ...defaults };
    for (const key of Object.keys(defaults)) {
      if (key !== 'page' && typeof saved[key] === typeof query[key]) {
        query[key] = saved[key];
      }
    }
    return query as T;
  } catch {
    return { ...defaults };
  }
}

export function saveQuery<T extends { page: number }>(
  list: string,
  username: string | undefined,
  query: T,
): void {
  if (username) {
    localStorage.setItem(storageKey(list, username), JSON.stringify({ ...query, page: 1 }));
  }
}

const storageKey = (list: string, username: string) => `manage2.${list}.list.${username}`;

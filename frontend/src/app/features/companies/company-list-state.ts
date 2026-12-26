import { loadSavedQuery, saveQuery } from '../../shared/list-state';
import { CompanyListQuery, DEFAULT_QUERY } from './company.model';

/** FR-12: filters, sorting and page size are remembered per user in this browser. */
export function loadListState(username: string | undefined): CompanyListQuery {
  return loadSavedQuery('companies', username, DEFAULT_QUERY);
}

export function saveListState(username: string | undefined, query: CompanyListQuery): void {
  saveQuery('companies', username, query);
}

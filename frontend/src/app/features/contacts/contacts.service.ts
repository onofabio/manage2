import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE } from '../../core/config/api';
import { Page } from '../companies/company.model';
import { ContactCompany, ContactData, ContactListItem, ContactListQuery } from './contact.model';

/** FR-30, FR-31: contacts of every company, and contacts without one. */
@Injectable({ providedIn: 'root' })
export class ContactsService {
  private readonly http = inject(HttpClient);

  list(query: ContactListQuery): Observable<Page<ContactListItem>> {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(query)) {
      const text = String(value).trim();
      if (text !== '') {
        params = params.set(key, text);
      }
    }
    return this.http.get<Page<ContactListItem>>(`${API_BASE}/contacts`, { params });
  }

  /** Companies the user can link a contact to, by name. */
  companyOptions(search: string): Observable<ContactCompany[]> {
    return this.http.get<ContactCompany[]>(`${API_BASE}/contacts/company-options`, {
      params: { search },
    });
  }

  create(data: ContactData): Observable<ContactListItem> {
    return this.http.post<ContactListItem>(`${API_BASE}/contacts`, data);
  }

  update(id: number, data: ContactData): Observable<ContactListItem> {
    return this.http.put<ContactListItem>(`${API_BASE}/contacts/${id}`, data);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE}/contacts/${id}`);
  }
}

import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE } from '../../core/config/api';
import { Page } from '../companies/company.model';
import {
  NewUserData,
  UserData,
  UserDeletionSummary,
  UserListItem,
  UserListQuery,
} from './user-admin.model';

/** FR-97: users management, for administrators only. */
@Injectable({ providedIn: 'root' })
export class UsersService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_BASE}/users`;

  list(query: UserListQuery): Observable<Page<UserListItem>> {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(query)) {
      const text = String(value).trim();
      if (text !== '') {
        params = params.set(key, text);
      }
    }
    return this.http.get<Page<UserListItem>>(this.url, { params });
  }

  create(data: NewUserData): Observable<UserListItem> {
    return this.http.post<UserListItem>(this.url, data);
  }

  update(id: number, data: UserData): Observable<UserListItem> {
    return this.http.put<UserListItem>(`${this.url}/${id}`, data);
  }

  deletionSummary(id: number): Observable<UserDeletionSummary> {
    return this.http.get<UserDeletionSummary>(`${this.url}/${id}/deletion-summary`);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.url}/${id}`);
  }
}

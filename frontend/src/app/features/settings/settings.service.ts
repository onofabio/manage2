import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { API_BASE } from '../../core/config/api';
import {
  GeneralSettings,
  LayoutData,
  LayoutSettings,
  LookupData,
  LookupItem,
  LookupTable,
  MessageKind,
  MessageSettings,
  ServerData,
  ServerKind,
  ServerSettings,
  Settings,
} from './settings.model';

/** FR-90 ... FR-98: settings page, for administrators only. */
@Injectable({ providedIn: 'root' })
export class SettingsService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_BASE}/settings`;

  readonly logoUrl = `${this.url}/layout/logo`;
  readonly previewUrl = `${this.url}/layout/preview`;

  load(): Observable<Settings> {
    return this.http.get<Settings>(this.url);
  }

  saveGeneral(data: GeneralSettings): Observable<GeneralSettings> {
    return this.http.put<GeneralSettings>(`${this.url}/general`, data);
  }

  saveServer(kind: ServerKind, data: ServerData): Observable<ServerSettings> {
    return this.http.put<ServerSettings>(`${this.url}/${kind}`, data);
  }

  saveMessage(kind: MessageKind, data: MessageSettings): Observable<MessageSettings> {
    return this.http.put<MessageSettings>(`${this.url}/${kind}`, data);
  }

  saveLayout(data: LayoutData): Observable<LayoutSettings> {
    return this.http.put<LayoutSettings>(`${this.url}/layout`, data);
  }

  uploadLogo(file: File): Observable<LayoutSettings> {
    const body = new FormData();
    body.set('file', file);
    return this.http.put<LayoutSettings>(this.logoUrl, body);
  }

  deleteLogo(): Observable<LayoutSettings> {
    return this.http.delete<LayoutSettings>(this.logoUrl);
  }

  items(table: LookupTable): Observable<LookupItem[]> {
    return this.http.get<LookupItem[]>(this.tableUrl(table));
  }

  createItem(table: LookupTable, data: LookupData): Observable<LookupItem> {
    return this.http.post<LookupItem>(this.tableUrl(table), data);
  }

  updateItem(table: LookupTable, id: number, data: LookupData): Observable<LookupItem> {
    return this.http.put<LookupItem>(`${this.tableUrl(table)}/${id}`, data);
  }

  deleteItem(table: LookupTable, id: number): Observable<void> {
    return this.http.delete<void>(`${this.tableUrl(table)}/${id}`);
  }

  private tableUrl(table: LookupTable): string {
    return `${this.url}/tables/${table.id}`;
  }
}

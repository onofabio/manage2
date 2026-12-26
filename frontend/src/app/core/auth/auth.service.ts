import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { TranslateService } from '@ngx-translate/core';
import { Observable, catchError, map, of, tap } from 'rxjs';

import { API_BASE } from '../config/api';
import { Locale, MenuLabels, User } from './user.model';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly translate = inject(TranslateService);

  private readonly _user = signal<User | null>(null);
  readonly user = this._user.asReadonly();
  readonly isLoggedIn = computed(() => this._user() !== null);
  readonly isAdmin = computed(() => this._user()?.is_administrator ?? false);

  login(username: string, password: string, locale: Locale): Observable<User> {
    return this.http
      .post<User>(`${API_BASE}/auth/login`, { username, password, locale })
      .pipe(tap((user) => this.setUser(user)));
  }

  logout(): Observable<void> {
    return this.http
      .post<void>(`${API_BASE}/auth/logout`, {})
      .pipe(tap(() => this._user.set(null)));
  }

  /** FR-05: the backend renews this session and closes the others of the user. */
  changePassword(current_password: string, new_password: string): Observable<void> {
    return this.http.put<void>(`${API_BASE}/auth/password`, { current_password, new_password });
  }

  /** Load the current session, if any. Returns true when the user is logged in. */
  loadSession(): Observable<boolean> {
    if (this._user()) {
      return of(true);
    }
    return this.http.get<User>(`${API_BASE}/auth/me`).pipe(
      tap((user) => this.setUser(user)),
      map(() => true),
      catchError(() => of(false)),
    );
  }

  /** FR-96: the menu follows the names just saved in the settings page. */
  setMenuLabels(menu_labels: MenuLabels): void {
    this._user.update((user) => user && { ...user, menu_labels });
  }

  clear(): void {
    this._user.set(null);
  }

  private setUser(user: User): void {
    this._user.set(user);
    this.translate.use(user.locale);
  }
}

import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { Injector, inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

import { API_BASE } from '../config/api';
import { AuthService } from './auth.service';

/**
 * Sends the session cookie to the API and sends the user back to login on 401.
 *
 * AuthService is resolved only when a 401 arrives: AuthService depends on TranslateService,
 * whose loader uses HttpClient, so injecting it eagerly here creates a circular dependency.
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith(API_BASE)) {
    return next(req);
  }
  const injector = inject(Injector);
  return next(req.clone({ withCredentials: true })).pipe(
    catchError((error: unknown) => {
      const isSessionCheck = req.url.endsWith('/auth/me') || req.url.endsWith('/auth/login');
      if (!isSessionCheck && error instanceof HttpErrorResponse && error.status === 401) {
        injector.get(AuthService).clear();
        void injector.get(Router).navigate(['/login']);
      }
      return throwError(() => error);
    }),
  );
};

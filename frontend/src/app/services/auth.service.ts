import { Injectable, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { TokenResponse, User } from '../models';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly tokenKey = 'bai_access';
  private readonly refreshKey = 'bai_refresh';
  private readonly roleKey = 'bai_role';
  private readonly rememberKey = 'bai_remember';

  readonly currentUser = signal<User | null>(null);
  readonly role = signal<string | null>(localStorage.getItem(this.roleKey) || sessionStorage.getItem(this.roleKey));
  readonly isAuthenticated = computed(() => !!this.getAccessToken());

  constructor(private http: HttpClient, private router: Router) {}

  login(email: string, password: string, rememberMe = false): Observable<TokenResponse> {
    return this.http
      .post<TokenResponse>(`${environment.apiUrl}/auth/login`, {
        email,
        password,
        remember_me: rememberMe,
      })
      .pipe(
        tap((res) => {
          const storage = rememberMe ? localStorage : sessionStorage;
          const other = rememberMe ? sessionStorage : localStorage;
          other.removeItem(this.tokenKey);
          other.removeItem(this.refreshKey);
          other.removeItem(this.roleKey);
          storage.setItem(this.tokenKey, res.access_token);
          storage.setItem(this.refreshKey, res.refresh_token);
          storage.setItem(this.roleKey, res.role);
          localStorage.setItem(this.rememberKey, String(rememberMe));
          this.role.set(res.role);
        })
      );
  }

  logout(): void {
    [localStorage, sessionStorage].forEach((s) => {
      s.removeItem(this.tokenKey);
      s.removeItem(this.refreshKey);
      s.removeItem(this.roleKey);
    });
    this.currentUser.set(null);
    this.role.set(null);
    this.router.navigate(['/login']);
  }

  getAccessToken(): string | null {
    return localStorage.getItem(this.tokenKey) || sessionStorage.getItem(this.tokenKey);
  }

  me(): Observable<User> {
    return this.http.get<User>(`${environment.apiUrl}/auth/me`).pipe(tap((u) => this.currentUser.set(u)));
  }

  forgotPassword(email: string): Observable<{ message: string }> {
    return this.http.post<{ message: string }>(
      `${environment.apiUrl}/auth/forgot-password?email=${encodeURIComponent(email)}`,
      {}
    );
  }

  hasRole(...roles: string[]): boolean {
    const r = this.role();
    return !!r && roles.includes(r);
  }
}

import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { AuditLog, ChatResponse, DocumentItem, MonitoringSummary, User } from '../models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  constructor(private http: HttpClient) {}

  chatQuery(query: string, conversationId?: number | null, useTools = true): Observable<ChatResponse> {
    return this.http.post<ChatResponse>(`${environment.apiUrl}/chat/query`, {
      query,
      conversation_id: conversationId ?? null,
      use_tools: useTools,
    });
  }

  listDocuments(): Observable<DocumentItem[]> {
    return this.http.get<DocumentItem[]>(`${environment.apiUrl}/documents`);
  }

  uploadDocument(file: File, version = '1.0', documentType = 'policy'): Observable<DocumentItem> {
    const form = new FormData();
    form.append('file', file);
    form.append('version', version);
    form.append('document_type', documentType);
    return this.http.post<DocumentItem>(`${environment.apiUrl}/documents/upload`, form);
  }

  monitoring(): Observable<MonitoringSummary> {
    return this.http.get<MonitoringSummary>(`${environment.apiUrl}/monitoring`);
  }

  monitoringSeries(): Observable<Record<string, number[]>> {
    return this.http.get<Record<string, number[]>>(`${environment.apiUrl}/monitoring/series`);
  }

  auditLogs(category?: string): Observable<AuditLog[]> {
    const q = category ? `?category=${category}` : '';
    return this.http.get<AuditLog[]>(`${environment.apiUrl}/audit${q}`);
  }

  listUsers(): Observable<User[]> {
    return this.http.get<User[]>(`${environment.apiUrl}/users`);
  }

  createUser(payload: Partial<User> & { password: string; role: string }): Observable<User> {
    return this.http.post<User>(`${environment.apiUrl}/users`, payload);
  }

  updateUser(id: number, payload: Partial<User> & { password?: string; role?: string }): Observable<User> {
    return this.http.put<User>(`${environment.apiUrl}/users/${id}`, payload);
  }

  deactivateUser(id: number): Observable<{ message: string }> {
    return this.http.delete<{ message: string }>(`${environment.apiUrl}/users/${id}`);
  }
}

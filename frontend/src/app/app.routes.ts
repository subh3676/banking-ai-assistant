import { Routes } from '@angular/router';
import { authGuard, roleGuard } from './guards/auth.guard';

export const routes: Routes = [
  { path: 'login', loadComponent: () => import('./auth/login/login.component').then(m => m.LoginComponent) },
  {
    path: '',
    loadComponent: () => import('./core/shell/shell.component').then(m => m.ShellComponent),
    canActivate: [authGuard],
    children: [
      { path: 'dashboard', loadComponent: () => import('./dashboard/dashboard.component').then(m => m.DashboardComponent) },
      { path: 'chat', loadComponent: () => import('./chat/chat.component').then(m => m.ChatComponent) },
      { path: 'upload', canActivate: [roleGuard('ADMIN', 'EMPLOYEE')], loadComponent: () => import('./upload/upload.component').then(m => m.UploadComponent) },
      { path: 'monitoring', canActivate: [roleGuard('ADMIN', 'EMPLOYEE')], loadComponent: () => import('./monitoring/monitoring.component').then(m => m.MonitoringComponent) },
      { path: 'admin', canActivate: [roleGuard('ADMIN')], loadComponent: () => import('./admin/admin.component').then(m => m.AdminComponent) },
      { path: 'audit', canActivate: [roleGuard('ADMIN', 'AUDITOR')], loadComponent: () => import('./audit/audit.component').then(m => m.AuditComponent) },
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
    ],
  },
  { path: '**', redirectTo: 'login' },
];

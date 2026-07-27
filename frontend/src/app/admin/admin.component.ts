import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatTableModule } from '@angular/material/table';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatDialogModule, MatDialog } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatChipsModule } from '@angular/material/chips';
import { ApiService } from '../services/api.service';
import { User } from '../models';

@Component({
  selector: 'app-admin',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatTableModule, MatButtonModule, MatCardModule, MatIconModule, MatDialogModule,
    MatFormFieldModule, MatInputModule, MatSelectModule,
    MatSlideToggleModule, MatSnackBarModule, MatChipsModule,
  ],
  templateUrl: './admin.component.html',
  styleUrl: './admin.component.scss',
})
export class AdminComponent implements OnInit {
  users = signal<User[]>([]);
  columns = ['email', 'full_name', 'role', 'is_active', 'created_at', 'actions'];
  roles = ['ADMIN', 'EMPLOYEE', 'CUSTOMER', 'AUDITOR'];

  showForm = signal(false);
  editMode = signal(false);
  form: any = { email: '', password: '', full_name: '', role: 'CUSTOMER', is_active: true };
  editId = 0;

  constructor(private api: ApiService, private snack: MatSnackBar) {}

  ngOnInit(): void { this.load(); }

  load(): void {
    this.api.listUsers().subscribe({ next: (u) => this.users.set(u) });
  }

  openCreate(): void {
    this.form = { email: '', password: '', full_name: '', role: 'CUSTOMER', is_active: true };
    this.editMode.set(false);
    this.showForm.set(true);
  }

  openEdit(user: User): void {
    this.form = { email: user.email, password: '', full_name: user.full_name, role: user.role, is_active: user.is_active };
    this.editId = user.id;
    this.editMode.set(true);
    this.showForm.set(true);
  }

  save(): void {
    if (this.editMode()) {
      const payload: any = { full_name: this.form.full_name, role: this.form.role, is_active: this.form.is_active };
      if (this.form.password) payload.password = this.form.password;
      this.api.updateUser(this.editId, payload).subscribe({
        next: () => { this.snack.open('User updated', 'OK', { duration: 2000 }); this.showForm.set(false); this.load(); },
        error: (e) => this.snack.open(e?.error?.detail || 'Error', 'OK', { duration: 3000 }),
      });
    } else {
      this.api.createUser(this.form).subscribe({
        next: () => { this.snack.open('User created', 'OK', { duration: 2000 }); this.showForm.set(false); this.load(); },
        error: (e) => this.snack.open(e?.error?.detail || 'Error', 'OK', { duration: 3000 }),
      });
    }
  }

  deactivate(user: User): void {
    if (!confirm(`Deactivate ${user.email}?`)) return;
    this.api.deactivateUser(user.id).subscribe({
      next: () => { this.snack.open('User deactivated', 'OK', { duration: 2000 }); this.load(); },
    });
  }
}

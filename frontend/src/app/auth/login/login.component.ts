import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatCardModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatCheckboxModule,
    MatIconModule,
    MatSnackBarModule,
  ],
  templateUrl: './login.component.html',
  styleUrl: './login.component.scss',
})
export class LoginComponent {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private router = inject(Router);
  private snack = inject(MatSnackBar);

  loading = signal(false);
  showForgot = signal(false);

  form = this.fb.group({
    email: ['admin@bank.ai', [Validators.required, Validators.email]],
    password: ['Admin@12345', Validators.required],
    rememberMe: [true],
  });

  forgotForm = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
  });

  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    const { email, password, rememberMe } = this.form.getRawValue();
    this.auth.login(email!, password!, !!rememberMe).subscribe({
      next: () => {
        this.auth.me().subscribe();
        this.router.navigate(['/dashboard']);
      },
      error: (err: any) => {
        this.loading.set(false);
        this.snack.open(err?.error?.detail || 'Login failed', 'Close', { duration: 3500 });
      },
      complete: () => this.loading.set(false),
    });
  }

  sendReset(): void {
    if (this.forgotForm.invalid) return;
    this.auth.forgotPassword(this.forgotForm.value.email!).subscribe({
      next: (res: { message: string }) => this.snack.open(res.message, 'Close', { duration: 4000 }),
      error: () => this.snack.open('Unable to process request', 'Close', { duration: 3000 }),
    });
  }
}

import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatTableModule } from '@angular/material/table';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatChipsModule } from '@angular/material/chips';
import { MatIconModule } from '@angular/material/icon';
import { ApiService } from '../services/api.service';
import { AuditLog } from '../models';

@Component({
  selector: 'app-audit',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatTableModule, MatFormFieldModule, MatSelectModule,
    MatChipsModule, MatIconModule,
  ],
  templateUrl: './audit.component.html',
  styleUrl: './audit.component.scss',
})
export class AuditComponent implements OnInit {
  logs = signal<AuditLog[]>([]);
  columns = ['event_type', 'event_category', 'details', 'user_id', 'success', 'created_at'];
  categories = ['', 'authentication', 'admin', 'policy', 'tool'];
  selectedCategory = '';

  constructor(private api: ApiService) {}

  ngOnInit(): void { this.load(); }

  load(): void {
    this.api.auditLogs(this.selectedCategory || undefined).subscribe({
      next: (l) => this.logs.set(l),
      error: () => this.logs.set([]),
    });
  }

  filterChanged(): void { this.load(); }
}

import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatChipsModule } from '@angular/material/chips';
import { ApiService } from '../services/api.service';
import { DocumentItem } from '../models';

@Component({
  selector: 'app-upload',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatCardModule, MatButtonModule, MatIconModule, MatTableModule,
    MatProgressBarModule, MatSnackBarModule, MatChipsModule,
  ],
  templateUrl: './upload.component.html',
  styleUrl: './upload.component.scss',
})
export class UploadComponent implements OnInit {
  documents = signal<DocumentItem[]>([]);
  uploading = signal(false);
  displayedColumns = ['name', 'document_type', 'current_version', 'status', 'page_count', 'created_at'];

  constructor(private api: ApiService, private snack: MatSnackBar) {}

  ngOnInit(): void { this.loadDocs(); }

  loadDocs(): void {
    this.api.listDocuments().subscribe({
      next: (docs: DocumentItem[]) => this.documents.set(docs),
      error: () => this.documents.set([]),
    });
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (!input.files?.length) return;
    const file = input.files[0];
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      this.snack.open('Only PDF files are allowed', 'Close', { duration: 3000 });
      return;
    }
    this.uploading.set(true);
    this.api.uploadDocument(file).subscribe({
      next: () => {
        this.snack.open('Document uploaded and indexed', 'Close', { duration: 3000 });
        this.uploading.set(false);
        this.loadDocs();
      },
      error: (err: any) => {
        this.snack.open(err?.error?.detail || 'Upload failed', 'Close', { duration: 4000 });
        this.uploading.set(false);
      },
    });
    input.value = '';
  }
}

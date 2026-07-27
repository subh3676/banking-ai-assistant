import { Component, signal, ViewChild, ElementRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ApiService } from '../services/api.service';
import { ChatMessage, SourceCitation } from '../models';

@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatCardModule, MatFormFieldModule, MatInputModule, MatButtonModule,
    MatIconModule, MatChipsModule, MatProgressBarModule, MatTooltipModule,
  ],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.scss',
})
export class ChatComponent {
  messages = signal<ChatMessage[]>([]);
  query = '';
  loading = signal(false);
  conversationId = signal<number | null>(null);
  selectedSources = signal<SourceCitation[]>([]);

  @ViewChild('chatScroll') chatScroll!: ElementRef;

  constructor(private api: ApiService) {}

  send(): void {
    const q = this.query.trim();
    if (!q) return;
    this.messages.update((m) => [...m, { role: 'user', content: q }]);
    this.query = '';
    this.loading.set(true);

    this.api.chatQuery(q, this.conversationId()).subscribe({
      next: (res) => {
        this.messages.update((m) => [
          ...m,
          { role: 'assistant', content: res.answer, sources: res.sources, toolUsed: res.tool_used },
        ]);
        if (res.conversation_id) this.conversationId.set(res.conversation_id);
        this.loading.set(false);
        setTimeout(() => this.scrollBottom(), 50);
      },
      error: (err) => {
        this.messages.update((m) => [
          ...m,
          { role: 'assistant', content: err?.error?.detail || 'An error occurred.' },
        ]);
        this.loading.set(false);
      },
    });
  }

  clearChat(): void {
    this.messages.set([]);
    this.conversationId.set(null);
    this.selectedSources.set([]);
  }

  showSources(sources: SourceCitation[]): void {
    this.selectedSources.set(sources);
  }

  copyText(text: string): void {
    navigator.clipboard.writeText(text);
  }

  scrollBottom(): void {
    if (this.chatScroll) {
      this.chatScroll.nativeElement.scrollTop = this.chatScroll.nativeElement.scrollHeight;
    }
  }

  onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.send();
    }
  }
}

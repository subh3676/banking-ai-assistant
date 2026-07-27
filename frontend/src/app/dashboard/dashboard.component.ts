import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { ApiService } from '../services/api.service';
import { MonitoringSummary } from '../models';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, MatCardModule, MatIconModule, MatProgressSpinnerModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss',
})
export class DashboardComponent implements OnInit {
  loading = signal(true);
  data = signal<MonitoringSummary | null>(null);

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.api.monitoring().subscribe({
      next: (d) => { this.data.set(d); this.loading.set(false); },
      error: () => {
        this.data.set({
          request_count: 0, error_count: 0, average_latency_ms: 0,
          total_tokens: 0, total_cost_usd: 0, policy_searches: 0,
          embedding_time_ms: 0, retrieval_time_ms: 0, llm_generation_time_ms: 0,
          monthly_cost_usd: 0,
        });
        this.loading.set(false);
      },
    });
  }
}

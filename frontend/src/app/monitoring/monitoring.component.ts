import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { ApiService } from '../services/api.service';
import { MonitoringSummary } from '../models';

@Component({
  selector: 'app-monitoring',
  standalone: true,
  imports: [CommonModule, MatCardModule, MatIconModule, MatProgressSpinnerModule],
  templateUrl: './monitoring.component.html',
  styleUrl: './monitoring.component.scss',
})
export class MonitoringComponent implements OnInit {
  data = signal<MonitoringSummary | null>(null);
  series = signal<Record<string, number[]>>({});
  loading = signal(true);

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.api.monitoring().subscribe({
      next: (d: MonitoringSummary) => { this.data.set(d); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
    this.api.monitoringSeries().subscribe({
      next: (s: Record<string, number[]>) => this.series.set(s),
    });
  }

  sparkline(values: number[]): string {
    if (!values?.length) return '';
    const max = Math.max(...values, 1);
    const h = 40;
    const w = 200;
    const step = w / Math.max(values.length - 1, 1);
    const points = values.map((v, i) => `${i * step},${h - (v / max) * h}`).join(' ');
    return points;
  }
}

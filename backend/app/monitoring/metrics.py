"""In-process metrics collector."""

from __future__ import annotations

import json
import threading
from collections import defaultdict
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models import Metric


class MetricsCollector:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.request_count = 0
        self.error_count = 0
        self.total_latency_ms = 0.0
        self.total_tokens = 0
        self.total_cost_usd = 0.0
        self.policy_searches = 0
        self.embedding_time_ms = 0.0
        self.retrieval_time_ms = 0.0
        self.llm_generation_time_ms = 0.0
        self.series: dict[str, list[float]] = defaultdict(list)

    def record_request(
        self,
        *,
        latency_ms: float,
        tokens: int = 0,
        cost_usd: float = 0.0,
        error: bool = False,
        policy_search: bool = False,
        embedding_ms: float = 0.0,
        retrieval_ms: float = 0.0,
        llm_ms: float = 0.0,
    ) -> None:
        with self._lock:
            self.request_count += 1
            if error:
                self.error_count += 1
            self.total_latency_ms += latency_ms
            self.total_tokens += tokens
            self.total_cost_usd += cost_usd
            if policy_search:
                self.policy_searches += 1
            self.embedding_time_ms += embedding_ms
            self.retrieval_time_ms += retrieval_ms
            self.llm_generation_time_ms += llm_ms
            self.series["latency"].append(latency_ms)
            self.series["tokens"].append(float(tokens))
            self.series["cost"].append(cost_usd)
            if error:
                self.series["errors"].append(1.0)
            else:
                self.series["errors"].append(0.0)
            self.series["requests"].append(1.0)

    def summary(self) -> dict[str, Any]:
        with self._lock:
            avg = self.total_latency_ms / self.request_count if self.request_count else 0.0
            return {
                "request_count": self.request_count,
                "error_count": self.error_count,
                "average_latency_ms": round(avg, 2),
                "total_tokens": self.total_tokens,
                "total_cost_usd": round(self.total_cost_usd, 6),
                "policy_searches": self.policy_searches,
                "embedding_time_ms": round(self.embedding_time_ms, 2),
                "retrieval_time_ms": round(self.retrieval_time_ms, 2),
                "llm_generation_time_ms": round(self.llm_generation_time_ms, 2),
                "monthly_cost_usd": round(self.total_cost_usd, 6),
                "series": {
                    "tokens": self.series["tokens"][-50:],
                    "latency": self.series["latency"][-50:],
                    "requests": self.series["requests"][-50:],
                    "errors": self.series["errors"][-50:],
                    "cost": self.series["cost"][-50:],
                },
            }

    def persist(self, db: Session, name: str, value: float, labels: dict | None = None) -> None:
        db.add(
            Metric(
                metric_name=name,
                metric_value=value,
                labels_json=json.dumps(labels or {}),
                created_at=datetime.utcnow(),
            )
        )
        db.commit()


metrics_collector = MetricsCollector()

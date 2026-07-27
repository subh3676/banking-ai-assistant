"""Monitoring and evaluation APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import AuditorUser, StaffUser
from app.database import get_db
from app.models import Evaluation
from app.monitoring.metrics import metrics_collector
from app.schemas import EvaluationOut, MonitoringSummary

router = APIRouter(tags=["Monitoring"])


@router.get("/monitoring", response_model=MonitoringSummary)
def get_monitoring(_: StaffUser):
    summary = metrics_collector.summary()
    return MonitoringSummary(
        request_count=summary["request_count"],
        error_count=summary["error_count"],
        average_latency_ms=summary["average_latency_ms"],
        total_tokens=summary["total_tokens"],
        total_cost_usd=summary["total_cost_usd"],
        policy_searches=summary["policy_searches"],
        embedding_time_ms=summary["embedding_time_ms"],
        retrieval_time_ms=summary["retrieval_time_ms"],
        llm_generation_time_ms=summary["llm_generation_time_ms"],
        monthly_cost_usd=summary["monthly_cost_usd"],
    )


@router.get("/monitoring/series")
def get_monitoring_series(_: StaffUser):
    return metrics_collector.summary().get("series", {})


@router.get("/evaluations", response_model=list[EvaluationOut])
def list_evaluations(_: AuditorUser, db: Session = Depends(get_db)):
    rows = db.query(Evaluation).order_by(Evaluation.id.desc()).limit(100).all()
    return rows

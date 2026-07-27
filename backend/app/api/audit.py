"""Audit log API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.deps import AuditorUser
from app.database import get_db
from app.models import AuditLog
from app.schemas import AuditLogOut

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("", response_model=list[AuditLogOut])
def list_audit_logs(
    _: AuditorUser,
    db: Session = Depends(get_db),
    category: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
):
    q = db.query(AuditLog).order_by(AuditLog.id.desc())
    if category:
        q = q.filter(AuditLog.event_category == category)
    return q.limit(limit).all()

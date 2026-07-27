"""Audit logging service."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models import AuditLog


def write_audit(
    db: Session,
    *,
    event_type: str,
    event_category: str,
    details: str = "",
    user_id: Optional[int] = None,
    ip_address: Optional[str] = None,
    success: bool = True,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        event_type=event_type,
        event_category=event_category,
        details=details,
        ip_address=ip_address,
        success=success,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

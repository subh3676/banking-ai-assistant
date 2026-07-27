"""Document upload and listing APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth.deps import CurrentUser, StaffUser
from app.database import get_db
from app.models import DocumentVersion, Policy
from app.rag.ingestion import ingestion_pipeline
from app.schemas import DocumentOut
from app.services.audit import write_audit

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    user: StaffUser,
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
    version: str = Form("1.0"),
    document_type: str = Form("policy"),
    description: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")

    path = ingestion_pipeline.save_upload(file.filename, content)
    try:
        policy = ingestion_pipeline.ingest(
            db,
            file_path=path,
            document_name=file.filename,
            document_type=document_type,
            version=version,
            uploaded_by=user.id,
            description=description or None,
        )
    except Exception as exc:  # noqa: BLE001
        write_audit(
            db,
            event_type="DOCUMENT_UPLOAD_FAILED",
            event_category="policy",
            details=str(exc),
            user_id=user.id,
            success=False,
        )
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    write_audit(
        db,
        event_type="DOCUMENT_UPLOADED",
        event_category="policy",
        details=f"Uploaded {file.filename} v{version}",
        user_id=user.id,
    )
    version_row = (
        db.query(DocumentVersion)
        .filter(DocumentVersion.policy_id == policy.id)
        .order_by(DocumentVersion.id.desc())
        .first()
    )
    return DocumentOut(
        id=policy.id,
        name=policy.name,
        document_type=policy.document_type,
        current_version=policy.current_version,
        status=policy.status,
        created_at=policy.created_at,
        updated_at=policy.updated_at,
        page_count=version_row.page_count if version_row else 0,
    )


@router.get("", response_model=list[DocumentOut])
def list_documents(_: CurrentUser, db: Session = Depends(get_db)):
    policies = db.query(Policy).order_by(Policy.id.desc()).all()
    results = []
    for p in policies:
        version_row = (
            db.query(DocumentVersion)
            .filter(DocumentVersion.policy_id == p.id)
            .order_by(DocumentVersion.id.desc())
            .first()
        )
        results.append(
            DocumentOut(
                id=p.id,
                name=p.name,
                document_type=p.document_type,
                current_version=p.current_version,
                status=p.status,
                created_at=p.created_at,
                updated_at=p.updated_at,
                page_count=version_row.page_count if version_row else 0,
            )
        )
    return results

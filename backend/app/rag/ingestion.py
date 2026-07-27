"""PDF ingestion: extract, chunk, embed, store."""

from __future__ import annotations

import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Chunk, DocumentStatus, DocumentVersion, EmbeddingsMetadata, Policy
from app.rag.vectorstore import vector_store

settings = get_settings()


class IngestionPipeline:
    def __init__(self) -> None:
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " "],
        )

    def extract_pages(self, pdf_path: str) -> List[dict]:
        reader = PdfReader(pdf_path)
        pages: List[dict] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append({"page_number": idx, "text": text})
        return pages

    def chunk_pages(self, pages: List[dict]) -> List[dict]:
        chunks: List[dict] = []
        chunk_number = 0
        for page in pages:
            page_chunks = self.splitter.split_text(page["text"])
            for text in page_chunks:
                if not text.strip():
                    continue
                chunk_number += 1
                chunks.append(
                    {
                        "chunk_number": chunk_number,
                        "chunk_text": text,
                        "page_number": page["page_number"],
                    }
                )
        return chunks

    def ingest(
        self,
        db: Session,
        *,
        file_path: str,
        document_name: str,
        document_type: str = "policy",
        version: str = "1.0",
        uploaded_by: int | None = None,
        description: str | None = None,
    ) -> Policy:
        policy = Policy(
            name=document_name,
            document_type=document_type,
            description=description,
            current_version=version,
            status=DocumentStatus.PROCESSING,
            uploaded_by=uploaded_by,
        )
        db.add(policy)
        db.flush()

        pages = self.extract_pages(file_path)
        chunks = self.chunk_pages(pages)

        doc_version = DocumentVersion(
            policy_id=policy.id,
            version=version,
            file_path=file_path,
            page_count=len(pages),
            notes=f"Ingested {len(chunks)} chunks",
        )
        db.add(doc_version)
        db.flush()

        chroma_records = []
        for ch in chunks:
            chroma_id = str(uuid.uuid4())
            chunk_row = Chunk(
                policy_id=policy.id,
                document_id=doc_version.id,
                chunk_number=ch["chunk_number"],
                chunk_text=ch["chunk_text"],
                page_number=ch["page_number"],
                chroma_id=chroma_id,
            )
            db.add(chunk_row)
            db.flush()
            db.add(
                EmbeddingsMetadata(
                    chunk_id=chunk_row.id,
                    model_name=settings.openai_embedding_model,
                    dimension=384 if (not settings.openai_api_key or settings.openai_api_key.startswith("sk-your-")) else 1536,
                )
            )
            chroma_records.append(
                {
                    "chunk_id": chroma_id,
                    "document_name": document_name,
                    "document_type": document_type,
                    "page_number": ch["page_number"],
                    "chunk_text": ch["chunk_text"],
                    "version": version,
                    "created_at": datetime.utcnow().isoformat(),
                }
            )

        try:
            vector_store.upsert_chunks(chroma_records)
            policy.status = DocumentStatus.INDEXED
        except Exception as exc:  # noqa: BLE001
            policy.status = DocumentStatus.FAILED
            doc_version.notes = f"Failed: {exc}"
            db.commit()
            raise

        db.commit()
        db.refresh(policy)
        return policy

    def save_upload(self, filename: str, content: bytes) -> str:
        os.makedirs(settings.upload_dir, exist_ok=True)
        safe_name = Path(filename).name
        dest = os.path.join(settings.upload_dir, f"{uuid.uuid4().hex}_{safe_name}")
        with open(dest, "wb") as f:
            f.write(content)
        return dest


ingestion_pipeline = IngestionPipeline()

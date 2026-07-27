"""ChromaDB vector store wrapper."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings
from app.embeddings.service import embedding_service

settings = get_settings()


class VectorStore:
    COLLECTION = "banking_policies"

    def __init__(self) -> None:
        os.makedirs(settings.chroma_persist_dir, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(self, records: List[dict[str, Any]]) -> None:
        if not records:
            return
        texts = [r["chunk_text"] for r in records]
        embeddings = embedding_service.embed_texts(texts)
        ids = [r["chunk_id"] for r in records]
        metadatas = [
            {
                "document_name": r["document_name"],
                "document_type": r.get("document_type", "policy"),
                "page_number": int(r.get("page_number", 1)),
                "version": r.get("version", "1.0"),
                "created_at": r.get("created_at", datetime.utcnow().isoformat()),
            }
            for r in records
        ]
        documents = texts
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents,
        )

    def similarity_search(
        self,
        query: str,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
        where: Optional[dict] = None,
    ) -> List[dict[str, Any]]:
        top_k = top_k or settings.rag_top_k
        threshold = threshold if threshold is not None else settings.rag_similarity_threshold
        query_embedding = embedding_service.embed_query(query)

        kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        results = self.collection.query(**kwargs)
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        ids = results.get("ids", [[]])[0]

        hits: List[dict[str, Any]] = []
        for doc, meta, dist, cid in zip(docs, metas, distances, ids):
            # cosine distance -> similarity
            score = 1.0 - float(dist)
            if score < threshold:
                continue
            hits.append(
                {
                    "chunk_id": cid,
                    "chunk_text": doc,
                    "document_name": meta.get("document_name", ""),
                    "document_type": meta.get("document_type", "policy"),
                    "page_number": int(meta.get("page_number", 1)),
                    "version": meta.get("version", "1.0"),
                    "score": score,
                }
            )
        return hits

    def delete_by_document(self, document_name: str) -> None:
        try:
            self.collection.delete(where={"document_name": document_name})
        except Exception:  # noqa: BLE001
            pass


vector_store = VectorStore()

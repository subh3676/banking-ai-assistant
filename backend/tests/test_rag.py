"""RAG ingestion and retrieval tests using direct vector store seeding."""

from __future__ import annotations


def test_ingestion_and_query(client, admin_token):
    from app.rag.vectorstore import vector_store

    records = [
        {
            "chunk_id": "test-chunk-1",
            "document_name": "Loan_Policy.pdf",
            "document_type": "policy",
            "page_number": 4,
            "chunk_text": (
                "Home loan eligibility requires minimum credit score of 700, "
                "stable employment for 2 years, and debt-to-income ratio below 40 percent."
            ),
            "version": "1.0",
            "created_at": "2026-07-27T00:00:00",
        },
        {
            "chunk_id": "test-chunk-2",
            "document_name": "Loan_Policy.pdf",
            "document_type": "policy",
            "page_number": 5,
            "chunk_text": "Maximum home loan tenure is 30 years for salaried customers.",
            "version": "1.0",
            "created_at": "2026-07-27T00:00:00",
        },
    ]
    vector_store.upsert_chunks(records)

    hits = vector_store.similarity_search(
        "home loan eligibility credit score",
        top_k=5,
        threshold=0.0,
    )
    assert len(hits) >= 1
    assert hits[0]["document_name"] == "Loan_Policy.pdf"

    resp = client.post(
        "/chat/query",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"query": "What is the home loan eligibility credit score requirement?", "use_tools": False},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "answer" in body
    assert isinstance(body["answer"], str)


def test_chunking_config():
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", ". ", " "],
    )
    text = "Banking policy paragraph. " * 80
    chunks = splitter.split_text(text)
    assert len(chunks) >= 1
    assert all(len(c) <= 1200 for c in chunks)


def test_weak_retrieval_fallback(client, admin_token):
    resp = client.post(
        "/chat/query",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"query": "xyzzy nonsense query with no matching documents", "use_tools": False},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "no reliable" in body["answer"].lower() or "could not find" in body["answer"].lower()

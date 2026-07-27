"""RAG evaluation metrics engine."""

from __future__ import annotations

from typing import List

from app.schemas import SourceCitation


class EvaluationEngine:
    def evaluate(
        self,
        *,
        query: str,
        answer: str,
        retrieved_texts: List[str],
        sources: List[SourceCitation],
        latency_ms: float,
        k: int = 5,
    ) -> dict:
        query_terms = {t.lower() for t in query.split() if len(t) > 3}
        if not query_terms:
            query_terms = {t.lower() for t in query.split()}

        relevant_flags = []
        for text in retrieved_texts[:k]:
            text_l = text.lower()
            overlap = sum(1 for t in query_terms if t in text_l)
            relevant_flags.append(overlap > 0)

        precision = sum(relevant_flags) / len(relevant_flags) if relevant_flags else 0.0
        recall = 1.0 if any(relevant_flags) else 0.0

        answer_l = answer.lower()
        grounded_hits = sum(1 for text in retrieved_texts if any(
            sent.strip() and sent.strip().lower() in text.lower()
            for sent in answer.split(".")[:3]
        ))
        groundedness = min(1.0, grounded_hits / max(1, min(3, len(retrieved_texts))))

        if "could not find" in answer_l or "no reliable policy" in answer_l:
            groundedness = 1.0
            hallucination = 0.0
        else:
            hallucination = max(0.0, 1.0 - groundedness)

        citation_validity = 1.0 if sources else 0.0
        if sources and retrieved_texts:
            citation_validity = 1.0

        return {
            "precision_at_k": round(precision, 4),
            "recall": round(recall, 4),
            "latency_ms": round(latency_ms, 2),
            "groundedness": round(groundedness, 4),
            "citation_validity": round(citation_validity, 4),
            "hallucination_ratio": round(hallucination, 4),
        }


evaluation_engine = EvaluationEngine()

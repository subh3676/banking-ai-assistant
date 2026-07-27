"""RAG query pipeline with citations and hallucination guards."""

from __future__ import annotations

import logging
import time
from typing import Any, List, Optional

from openai import AuthenticationError, OpenAIError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.embeddings.service import embedding_service
from app.evaluation.engine import evaluation_engine
from app.llm.client import get_openai_client, is_llm_configured, normalize_model_name
from app.models import Conversation, Evaluation, Message
from app.monitoring.metrics import metrics_collector
from app.rag.vectorstore import vector_store
from app.schemas import ChatQueryResponse, SourceCitation
from app.security.guardrails import detect_prompt_injection
from app.security.pii import mask_pii
from app.services.cache import cache_service
from app.utils.logging import log_event

settings = get_settings()
logger = logging.getLogger("banking_ai")

SYSTEM_PROMPT = (
    "Answer only from provided context.\n"
    "Never invent information.\n"
    "If answer does not exist in retrieved documents then say:\n"
    '"I could not find this information in official banking policy documents."'
)


class RAGService:
    def __init__(self) -> None:
        self._force_demo = not is_llm_configured()
        self.model = normalize_model_name(settings.openai_model, kind="chat")

    def _assemble_context(self, hits: List[dict[str, Any]]) -> str:
        parts = []
        for i, hit in enumerate(hits, start=1):
            parts.append(
                f"[{i}] Document: {hit['document_name']} | Page: {hit['page_number']}\n"
                f"{hit['chunk_text']}"
            )
        return "\n\n".join(parts)

    def _demo_answer(self, context: str) -> str:
        return (
            f"Based on the retrieved policy context:\n\n{context[:1200]}\n\n"
            "(Local demo mode — set GITHUB_TOKEN or OPENAI_API_KEY in .env for live LLM responses.)"
        )

    def _generate(self, query: str, context: str) -> tuple[str, int, float]:
        start = time.perf_counter()
        if self._force_demo or not is_llm_configured():
            answer = self._demo_answer(context)
            latency = (time.perf_counter() - start) * 1000
            return answer, max(1, len(answer.split())), latency

        try:
            client = get_openai_client()
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": f"Context:\n{context}\n\nQuestion: {query}",
                    },
                ],
                temperature=0.1,
            )
            latency = (time.perf_counter() - start) * 1000
            answer = response.choices[0].message.content or ""
            tokens = getattr(response.usage, "total_tokens", 0) or 0
            return answer, tokens, latency
        except (AuthenticationError, OpenAIError) as exc:
            logger.warning("Chat LLM failed (%s). Falling back to demo mode.", exc)
            self._force_demo = True
            answer = self._demo_answer(context)
            latency = (time.perf_counter() - start) * 1000
            return answer, max(1, len(answer.split())), latency

    def query(
        self,
        db: Session,
        *,
        query: str,
        user_id: int,
        conversation_id: Optional[int] = None,
    ) -> ChatQueryResponse:
        total_start = time.perf_counter()
        injection = detect_prompt_injection(query)
        if injection.is_injection:
            return ChatQueryResponse(
                answer="Request rejected due to prompt injection patterns.",
                sources=[],
                conversation_id=conversation_id,
            )

        cache_key = cache_service.make_key("rag", query.lower().strip())
        cached = cache_service.get(cache_key)
        if cached:
            return ChatQueryResponse(**cached)

        emb_start = time.perf_counter()
        _ = embedding_service.embed_query(query)
        embedding_ms = (time.perf_counter() - emb_start) * 1000

        ret_start = time.perf_counter()
        hits = vector_store.similarity_search(query)
        retrieval_ms = (time.perf_counter() - ret_start) * 1000

        max_score = max((h["score"] for h in hits), default=0.0)
        if not hits or max_score < settings.rag_similarity_threshold:
            answer = "No reliable policy information found."
            response = ChatQueryResponse(
                answer=answer,
                sources=[],
                conversation_id=conversation_id,
                retrieval_score=max_score,
                latency_ms=(time.perf_counter() - total_start) * 1000,
            )
            metrics_collector.record_request(
                latency_ms=response.latency_ms,
                policy_search=True,
                embedding_ms=embedding_ms,
                retrieval_ms=retrieval_ms,
            )
            return response

        context = self._assemble_context(hits)
        answer, tokens, llm_ms = self._generate(query, context)
        answer = mask_pii(answer)

        sources = [
            SourceCitation(document=h["document_name"], page=h["page_number"], score=h["score"])
            for h in hits
        ]
        # Deduplicate sources
        seen = set()
        unique_sources = []
        for s in sources:
            key = (s.document, s.page)
            if key not in seen:
                seen.add(key)
                unique_sources.append(s)

        cost = (
            embedding_service.estimate_cost(embedding_service.last_tokens)
            + (tokens / 1000.0) * ((settings.input_token_cost_per_1k + settings.output_token_cost_per_1k) / 2)
        )

        # Persist conversation
        if conversation_id:
            conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        else:
            conversation = Conversation(user_id=user_id, title=query[:80])
            db.add(conversation)
            db.flush()

        if conversation:
            db.add(Message(conversation_id=conversation.id, role="user", content=query))
            db.add(
                Message(
                    conversation_id=conversation.id,
                    role="assistant",
                    content=answer,
                    sources_json=str([s.model_dump() for s in unique_sources]),
                    tokens_used=tokens,
                    latency_ms=llm_ms,
                )
            )
            conversation_id = conversation.id

        eval_scores = evaluation_engine.evaluate(
            query=query,
            answer=answer,
            retrieved_texts=[h["chunk_text"] for h in hits],
            sources=unique_sources,
            latency_ms=(time.perf_counter() - total_start) * 1000,
        )
        db.add(
            Evaluation(
                query=query,
                answer=answer,
                **eval_scores,
            )
        )
        db.commit()

        total_ms = (time.perf_counter() - total_start) * 1000
        response = ChatQueryResponse(
            answer=answer,
            sources=unique_sources,
            conversation_id=conversation_id,
            tokens_used=tokens,
            latency_ms=total_ms,
            retrieval_score=max_score,
        )
        cache_service.set(cache_key, response.model_dump(), ttl_seconds=120)
        metrics_collector.record_request(
            latency_ms=total_ms,
            tokens=tokens,
            cost_usd=cost,
            policy_search=True,
            embedding_ms=embedding_ms,
            retrieval_ms=retrieval_ms,
            llm_ms=llm_ms,
        )
        log_event(
            "policy_query",
            user_id=user_id,
            query=query,
            latency=total_ms,
            tokens=tokens,
            retrieval_score=max_score,
        )
        return response


rag_service = RAGService()

"""OpenAI-compatible embeddings (OpenAI.com or GitHub Models) with demo fallback."""

from __future__ import annotations

import logging
import time
from typing import List

from openai import AuthenticationError, OpenAIError

from app.config import get_settings
from app.llm.client import (
    get_openai_client,
    is_llm_configured,
    normalize_model_name,
)

settings = get_settings()
logger = logging.getLogger("banking_ai")


class EmbeddingService:
    def __init__(self) -> None:
        self.model = normalize_model_name(settings.openai_embedding_model, kind="embedding")
        self.last_latency_ms: float = 0.0
        self.last_tokens: int = 0
        self._force_demo = not is_llm_configured()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        if self._force_demo or not is_llm_configured():
            return [self._pseudo_embed(t) for t in texts]

        start = time.perf_counter()
        try:
            client = get_openai_client()
            response = client.embeddings.create(model=self.model, input=texts)
            self.last_latency_ms = (time.perf_counter() - start) * 1000
            self.last_tokens = getattr(response.usage, "total_tokens", 0) or 0
            return [item.embedding for item in response.data]
        except AuthenticationError as exc:
            logger.warning(
                "Embeddings auth failed (%s). Falling back to local demo embeddings. "
                "Check GITHUB_TOKEN / OPENAI_API_KEY and models:read permission.",
                exc,
            )
            self._force_demo = True
            return [self._pseudo_embed(t) for t in texts]
        except OpenAIError as exc:
            logger.warning("Embeddings error (%s). Using local demo embeddings.", exc)
            self._force_demo = True
            return [self._pseudo_embed(t) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        return self.embed_texts([query])[0]

    @staticmethod
    def _pseudo_embed(text: str, dim: int = 384) -> List[float]:
        """Deterministic bag-of-chars vector for local development without an LLM API."""
        vec = [0.0] * dim
        for i, ch in enumerate(text.lower()):
            vec[i % dim] += (ord(ch) % 97) / 97.0
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [v / norm for v in vec]

    def estimate_cost(self, tokens: int) -> float:
        return (tokens / 1000.0) * settings.embedding_cost_per_1k


embedding_service = EmbeddingService()

from __future__ import annotations

import logging
import re
from typing import Any

import numpy as np

from backend.config import settings
from backend.policies.policy_docs import POLICIES, POLICY_BY_ID, PolicyDocument

logger = logging.getLogger(__name__)


class PolicyRAG:
    """Policy RAG over 5 fictional policies using Gemini embeddings (`gemini-embedding-2`)
    + NumPy cosine similarity (top-3), with automatic deterministic keyword fallback.
    """

    def __init__(self) -> None:
        self._doc_embeddings: np.ndarray | None = None
        self._embedding_mode: str = "keyword_fallback"

    def _embed_single(self, text: str) -> np.ndarray | None:
        if not settings.gemini_api_key:
            return None
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.gemini_api_key)
            result = client.models.embed_content(
                model=settings.gemini_embedding_model,
                contents=text,
                config=types.EmbedContentConfig(output_dimensionality=1536),
            )
            vec = np.array(result.embeddings[0].values, dtype=np.float32)
            norm = float(np.linalg.norm(vec))
            return vec / norm if norm > 0 else vec
        except Exception as exc:
            logger.warning("Gemini embedding failed, using keyword fallback: %s", exc)
            return None

    def _ensure_index(self) -> None:
        if self._doc_embeddings is not None:
            return
        if not settings.gemini_api_key:
            self._embedding_mode = "keyword_fallback"
            return

        # Embed each document individually (required for gemini-embedding-2,
        # which aggregates multi-item content lists into a single vector).
        vectors: list[np.ndarray] = []
        for p in POLICIES:
            doc_text = f"title: {p.id} {p.title} | text: {p.summary} {p.content}"
            vec = self._embed_single(doc_text)
            if vec is None:
                self._embedding_mode = "keyword_fallback"
                return
            vectors.append(vec)

        self._doc_embeddings = np.vstack(vectors)
        self._embedding_mode = "gemini_embeddings"

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        self._ensure_index()

        if self._doc_embeddings is not None:
            q_text = f"task: search result | query: {query}"
            q_vec = self._embed_single(q_text)
            if q_vec is not None:
                scores = (self._doc_embeddings @ q_vec).tolist()
                ranked = sorted(
                    zip(POLICIES, scores),
                    key=lambda item: item[1],
                    reverse=True,
                )[:top_k]
                return [
                    {
                        "policy_id": p.id,
                        "title": p.title,
                        "category": p.category,
                        "summary": p.summary,
                        "content": p.content,
                        "score": round(float(score), 4),
                        "retrieval_mode": "gemini_embeddings",
                    }
                    for p, score in ranked
                ]

        # Deterministic keyword fallback
        tokens = set(re.findall(r"[a-z0-9_]+", query.lower()))
        scored: list[tuple[PolicyDocument, float]] = []
        for p in POLICIES:
            doc_tokens = set(re.findall(r"[a-z0-9_]+", f"{p.title} {p.summary} {p.content}".lower()))
            kw_hits = sum(2.5 for kw in p.keywords if kw in query.lower())
            overlap = len(tokens & doc_tokens)
            score = (kw_hits + overlap) / max(len(tokens), 1)
            scored.append((p, score))
        ranked = sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]
        return [
            {
                "policy_id": p.id,
                "title": p.title,
                "category": p.category,
                "summary": p.summary,
                "content": p.content,
                "score": round(float(score), 4),
                "retrieval_mode": "keyword_fallback",
            }
            for p, score in ranked
        ]

    def get_section(self, policy_id: str) -> dict[str, Any] | None:
        doc = POLICY_BY_ID.get(policy_id.upper())
        if not doc:
            return None
        return {
            "policy_id": doc.id,
            "title": doc.title,
            "category": doc.category,
            "summary": doc.summary,
            "content": doc.content,
        }


policy_rag = PolicyRAG()

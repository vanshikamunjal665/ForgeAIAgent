"""Deterministic local retrieval: TF-IDF cosine similarity plus lexical overlap."""

# mypy: disable-error-code=import-untyped
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import Settings, get_settings
from .schemas import Chunk
from .utils import overlap_score, tokens

COSINE_WEIGHT = 0.85
LEXICAL_WEIGHT = 0.15


@dataclass
class Hit:
    chunk: Chunk
    score: float


class RetrievalEngine:
    """Rank chunks without any model call; identical inputs give identical hits."""

    def __init__(self, chunks: list[Chunk], settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.chunks = [chunk for chunk in chunks if chunk.text and chunk.text.strip()]
        self._default_top_k = max(0, self.settings.forgeai_top_k)
        self._default_threshold = float(self.settings.forgeai_threshold)
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix: Any = None
        self._build()

    def _build(self) -> None:
        """Fit TF-IDF once; an unusable vocabulary leaves the engine empty."""
        if not self.chunks:
            return
        corpus = [chunk.text for chunk in self.chunks]
        try:
            vectorizer = TfidfVectorizer(lowercase=True, stop_words="english")
            matrix = vectorizer.fit_transform(corpus)
        except (ValueError, LookupError):
            # Some installations lack the English stop-word corpus.
            try:
                vectorizer = TfidfVectorizer(lowercase=True)
                matrix = vectorizer.fit_transform(corpus)
            except (ValueError, LookupError):
                return
        self._vectorizer = vectorizer
        self._matrix = matrix

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        threshold: float | None = None,
    ) -> list[Hit]:
        """Return up to top_k chunks scoring at least threshold, best first."""
        query = (query or "").strip()
        if not query or not tokens(query):
            return []
        if self._vectorizer is None or self._matrix is None:
            return []

        limit = self._default_top_k if top_k is None else int(top_k)
        floor = self._default_threshold if threshold is None else float(threshold)
        if limit <= 0:
            return []

        try:
            query_vector = self._vectorizer.transform([query])
            similarities = cosine_similarity(query_vector, self._matrix).ravel()
        except (ValueError, TypeError, AttributeError):
            return []

        hits: list[Hit] = []
        for index, raw_score in enumerate(similarities):
            cosine = float(raw_score) if math.isfinite(float(raw_score)) else 0.0
            lexical = overlap_score(query, self.chunks[index].text)
            score = min(1.0, max(0.0, COSINE_WEIGHT * cosine + LEXICAL_WEIGHT * lexical))
            if score >= floor:
                hits.append(Hit(chunk=self.chunks[index], score=score))
        hits.sort(key=lambda hit: (-hit.score, hit.chunk.chunk_id))
        return hits[:limit]

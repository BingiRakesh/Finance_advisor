from __future__ import annotations

from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.models import Transaction


@dataclass
class RetrievedChunk:
    text: str
    score: float


class TransactionRAG:
    """Lightweight in-memory RAG: TF-IDF over transaction lines (no vector DB)."""

    def __init__(self, transactions: list[Transaction]) -> None:
        self._lines = [t.to_line() for t in transactions]
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        if self._lines:
            self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self._matrix = self._vectorizer.fit_transform(self._lines)

    def retrieve(self, query: str, top_k: int = 6) -> list[RetrievedChunk]:
        if not self._lines or self._vectorizer is None or self._matrix is None:
            return []
        q_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self._matrix).flatten()
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [RetrievedChunk(text=self._lines[i], score=float(s)) for i, s in ranked if s > 0]

    def context_block(self, query: str, top_k: int = 6) -> str:
        chunks = self.retrieve(query, top_k=top_k)
        if not chunks:
            return "No matching transactions found."
        return "\n".join(f"- ({c.score:.2f}) {c.text}" for c in chunks)

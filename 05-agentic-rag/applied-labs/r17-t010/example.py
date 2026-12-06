"""Deterministic lexical retriever test double using only the Python standard library."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Mapping

FIXTURE_DOCUMENTS: dict[str, str] = {
    "A": "red apple",
    "B": "green apple",
    "C": "blue sky",
}

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class RetrievalHit:
    """Single ranked retrieval hit with document citation ID, text, and overlap score."""

    doc_id: str
    text: str
    score: int


def tokenize(text: str) -> set[str]:
    """Normalize text to a set of lowercase alphanumeric tokens."""
    return set(_TOKEN_PATTERN.findall(text.lower()))


class LexicalRetrieverDouble:
    """In-memory deterministic lexical retriever over a small fixture corpus."""

    def __init__(self, documents: Mapping[str, str] | None = None) -> None:
        source = FIXTURE_DOCUMENTS if documents is None else documents
        self._documents: dict[str, str] = dict(source)
        self._doc_tokens: dict[str, set[str]] = {
            doc_id: tokenize(text) for doc_id, text in self._documents.items()
        }

    def search(self, query: str) -> list[RetrievalHit]:
        """Return hits with positive token overlap, sorted by (-score, doc_id)."""
        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        hits: list[RetrievalHit] = []
        for doc_id, doc_tokens in self._doc_tokens.items():
            score = len(query_tokens & doc_tokens)
            if score > 0:
                hits.append(
                    RetrievalHit(
                        doc_id=doc_id,
                        text=self._documents[doc_id],
                        score=score,
                    )
                )

        hits.sort(key=lambda hit: (-hit.score, hit.doc_id))
        return hits


if __name__ == "__main__":
    retriever = LexicalRetrieverDouble()
    for query in ("red apple", "ocean"):
        summary = [(hit.doc_id, hit.score) for hit in retriever.search(query)]
        print(f"query={query!r} -> {summary}")

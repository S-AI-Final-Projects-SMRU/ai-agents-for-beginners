"""Lexical retriever test double and local simulation for Lesson 05.

Simulation / Test Double Notice:
    This module is a deterministic lexical test double and local simulation
    using the Python standard library only. It is NOT a production vector
    search, embedding model, or cloud retrieval service, and makes no claims
    about real hardware, cloud services, or trained-model performance.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re

FIXTURE_DOCUMENTS: dict[str, str] = {
    "A": "red apple",
    "B": "green apple",
    "C": "blue sky",
}

CASE_FIXTURES: dict[str, object] = {
    "smallest_valid": ["sky", "red"],
    "core_ranking": ["red apple"],
    "boundaries": {
        "tie": "apple",
        "zero_overlap": "ocean",
        "empty": "",
        "whitespace": "   ",
        "punctuation_only": "?!.",
        "case_and_punctuation": "RED, Apple!",
    },
    "invalid": [None, 123],
}


@dataclass(frozen=True)
class RetrievalHit:
    """Single ranked retrieval hit with its document citation ID."""

    doc_id: str
    text: str
    score: int


def tokenize(text: str) -> set[str]:
    """Normalize text to a set of lowercase alphanumeric tokens."""
    if not isinstance(text, str):
        raise TypeError("Input text must be a str.")
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class LexicalRetrieverDouble:
    """Deterministic in-memory lexical overlap retriever test double."""

    def __init__(self, documents: Mapping[str, str] | None = None) -> None:
        source = FIXTURE_DOCUMENTS if documents is None else documents
        if not isinstance(source, Mapping):
            raise TypeError("Documents must be a mapping of doc_id to text.")
        if not source:
            raise ValueError("Documents mapping must not be empty.")

        validated_docs: dict[str, str] = {}
        doc_tokens: dict[str, set[str]] = {}
        for doc_id, doc_text in source.items():
            if not isinstance(doc_id, str):
                raise TypeError("Document ID must be a str.")
            if not doc_id.strip():
                raise ValueError("Document ID must be a non-empty str.")
            if not isinstance(doc_text, str):
                raise TypeError("Document text must be a str.")
            validated_docs[doc_id] = doc_text
            doc_tokens[doc_id] = tokenize(doc_text)

        self._documents = validated_docs
        self._doc_tokens = doc_tokens

    def search(self, query: str) -> list[RetrievalHit]:
        """Return hits with score >= 1 ordered by (-score, doc_id)."""
        if not isinstance(query, str):
            raise TypeError("Query must be a str.")

        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        hits: list[RetrievalHit] = []
        for doc_id, doc_tokens in self._doc_tokens.items():
            score = len(query_tokens & doc_tokens)
            if score >= 1:
                hits.append(
                    RetrievalHit(
                        doc_id=doc_id,
                        text=self._documents[doc_id],
                        score=score,
                    )
                )

        hits.sort(key=lambda hit: (-hit.score, hit.doc_id))
        return hits


def _summarize_hits(hits: list[RetrievalHit]) -> list[tuple[str, int]]:
    """Return compact (doc_id, score) pairs for display."""
    return [(hit.doc_id, hit.score) for hit in hits]


def main() -> None:
    """Run and display key lexical test double simulation scenarios."""
    print(
        "R17-T002 Lexical Test Double & Local Simulation "
        "(not production vector search; stdlib only)"
    )
    retriever = LexicalRetrieverDouble()

    cli_cases: list[tuple[str, object]] = [
        ("smallest_valid", CASE_FIXTURES["smallest_valid"][0]),  # "sky"
        ("core_ranking", CASE_FIXTURES["core_ranking"][0]),  # "red apple"
        ("tie_boundary", CASE_FIXTURES["boundaries"]["tie"]),  # "apple"
        ("zero_overlap", CASE_FIXTURES["boundaries"]["zero_overlap"]),  # "ocean"
        ("empty_token_boundary", CASE_FIXTURES["boundaries"]["whitespace"]),  # "   "
        ("invalid_query", CASE_FIXTURES["invalid"][0]),  # None
    ]

    for label, query in cli_cases:
        try:
            hits = retriever.search(query)  # type: ignore[arg-type]
            print(f"[{label}] query={query!r} -> {_summarize_hits(hits)}")
        except TypeError as exc:
            print(f"[{label}] query={query!r} -> TypeError({exc})")


if __name__ == "__main__":
    main()

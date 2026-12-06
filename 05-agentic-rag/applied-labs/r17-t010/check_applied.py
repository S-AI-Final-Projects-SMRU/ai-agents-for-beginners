#!/usr/bin/env python3
"""Applied verification checks for the R17-T010 lexical retriever test double."""

from __future__ import annotations

from pathlib import Path
import sys

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import LexicalRetrieverDouble  # noqa: E402


def _scores(retriever: LexicalRetrieverDouble, query: str) -> list[tuple[str, int]]:
    return [(hit.doc_id, hit.score) for hit in retriever.search(query)]


def main() -> int:
    retriever = LexicalRetrieverDouble()

    try:
        q1_actual = _scores(retriever, "GREEN Apple")
        q1_expected = [("B", 2), ("A", 1)]
        assert q1_actual == q1_expected, f"Q1 failed: expected {q1_expected}, got {q1_actual}"
        print(f"[PASS] Q1 (Predict output): 'GREEN Apple' -> {q1_actual}")

        q2_actual = _scores(retriever, "ocean")
        q2_expected: list[tuple[str, int]] = []
        assert q2_actual == q2_expected, f"Q2 failed: expected {q2_expected}, got {q2_actual}"
        print(f"[PASS] Q2 (Diagnose zero-overlap miss): 'ocean' -> {q2_actual}")

        for boundary_query in ("", "   ", "?!."):
            actual = _scores(retriever, boundary_query)
            assert actual == [], (
                f"Q3 failed for {boundary_query!r}: expected [], got {actual}"
            )
        print("[PASS] Q3 (Boundary policy): '', '   ', '?!.' -> []")
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

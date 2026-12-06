"""Unit tests for the deterministic lexical retriever test double."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import LexicalRetrieverDouble  # noqa: E402


class LexicalRetrieverDoubleTests(unittest.TestCase):
    """Verify ranking, tie-breaking, normalization, boundaries, and CLI output."""

    def setUp(self) -> None:
        self.retriever = LexicalRetrieverDouble()

    def _scores(self, query: str) -> list[tuple[str, int]]:
        return [(hit.doc_id, hit.score) for hit in self.retriever.search(query)]

    def test_normal_query(self) -> None:
        self.assertEqual(self._scores("red apple"), [("A", 2), ("B", 1)])

    def test_tie_break_query(self) -> None:
        self.assertEqual(self._scores("apple"), [("A", 1), ("B", 1)])

    def test_unmatched_query(self) -> None:
        self.assertEqual(self._scores("ocean"), [])

    def test_blank_and_punctuation_queries(self) -> None:
        for query in ("   ", "!!!"):
            with self.subTest(query=query):
                self.assertEqual(self._scores(query), [])

    def test_case_normalization(self) -> None:
        self.assertEqual(self._scores("BLUE Sky"), [("C", 2)])

    def test_cli_execution_fresh_process(self) -> None:
        result = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=True,
        )
        lines = result.stdout.strip().splitlines()
        self.assertIn("query='red apple' -> [('A', 2), ('B', 1)]", lines)
        self.assertIn("query='ocean' -> []", lines)


if __name__ == "__main__":
    unittest.main()

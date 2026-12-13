"""Unit tests for the R17-T002 lexical retriever test double."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    CASE_FIXTURES,
    FIXTURE_DOCUMENTS,
    LexicalRetrieverDouble,
    RetrievalHit,
    tokenize,
)


class TestLexicalRetrieverDouble(unittest.TestCase):
    """Tests covering smallest valid, core ranking, boundaries, and invalid inputs."""

    def setUp(self) -> None:
        self.retriever = LexicalRetrieverDouble()

    def test_smallest_valid_cases(self) -> None:
        sky_hits = self.retriever.search("sky")
        self.assertEqual([(h.doc_id, h.score) for h in sky_hits], [("C", 1)])
        self.assertEqual(
            sky_hits,
            [RetrievalHit(doc_id="C", text=FIXTURE_DOCUMENTS["C"], score=1)],
        )

        red_hits = self.retriever.search("red")
        self.assertEqual([(h.doc_id, h.score) for h in red_hits], [("A", 1)])

    def test_core_ranking_with_citations(self) -> None:
        hits = self.retriever.search("red apple")
        self.assertEqual([(h.doc_id, h.score) for h in hits], [("A", 2), ("B", 1)])
        self.assertEqual([h.doc_id for h in hits], ["A", "B"])
        self.assertEqual(hits[0].text, "red apple")
        self.assertEqual(hits[1].text, "green apple")

    def test_boundary_tie_break_deterministic(self) -> None:
        hits = self.retriever.search("apple")
        self.assertEqual([(h.doc_id, h.score) for h in hits], [("A", 1), ("B", 1)])

    def test_boundary_zero_overlap(self) -> None:
        self.assertEqual(self.retriever.search("ocean"), [])

    def test_boundary_empty_whitespace_and_punctuation_only(self) -> None:
        for query in ("", "   ", "?!."):
            with self.subTest(query=query):
                self.assertEqual(self.retriever.search(query), [])

    def test_boundary_case_and_punctuation_normalization(self) -> None:
        hits = self.retriever.search("RED, Apple!")
        self.assertEqual([(h.doc_id, h.score) for h in hits], [("A", 2), ("B", 1)])

    def test_invalid_query_types_raise_type_error(self) -> None:
        for bad_query in CASE_FIXTURES["invalid"]:  # type: ignore[attr-defined]
            with self.subTest(bad_query=bad_query):
                with self.assertRaises(TypeError):
                    self.retriever.search(bad_query)  # type: ignore[arg-type]

        with self.assertRaises(TypeError):
            tokenize(None)  # type: ignore[arg-type]

    def test_invalid_documents_raise_errors(self) -> None:
        with self.assertRaises(ValueError):
            LexicalRetrieverDouble({})
        with self.assertRaises(ValueError):
            LexicalRetrieverDouble({"": "red apple"})
        with self.assertRaises(TypeError):
            LexicalRetrieverDouble({"A": 123})  # type: ignore[dict-item]

    def test_cli_fresh_process(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn(
            "R17-T002 Lexical Test Double & Local Simulation "
            "(not production vector search; stdlib only)",
            proc.stdout,
        )
        self.assertIn("[smallest_valid] query='sky' -> [('C', 1)]", proc.stdout)
        self.assertIn(
            "[core_ranking] query='red apple' -> [('A', 2), ('B', 1)]", proc.stdout
        )
        self.assertIn(
            "[tie_boundary] query='apple' -> [('A', 1), ('B', 1)]", proc.stdout
        )
        self.assertIn("[zero_overlap] query='ocean' -> []", proc.stdout)
        self.assertIn("[empty_token_boundary] query='   ' -> []", proc.stdout)
        self.assertIn(
            "[invalid_query] query=None -> TypeError(Query must be a str.)",
            proc.stdout,
        )


if __name__ == "__main__":
    unittest.main()

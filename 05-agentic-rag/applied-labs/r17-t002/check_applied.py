"""Applied check script for the R17-T002 lexical retriever test double."""

from __future__ import annotations

from pathlib import Path
import sys

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import LexicalRetrieverDouble  # noqa: E402


def main() -> None:
    """Verify smallest valid, core ranking, boundary, and invalid-type cases."""
    retriever = LexicalRetrieverDouble()

    sky = [(h.doc_id, h.score) for h in retriever.search("sky")]
    assert sky == [("C", 1)], f"expected [('C', 1)], got {sky!r}"
    print("[PASS] smallest valid ('sky'): [('C', 1)]")

    red_apple = [(h.doc_id, h.score) for h in retriever.search("red apple")]
    assert red_apple == [("A", 2), ("B", 1)], (
        f"expected [('A', 2), ('B', 1)], got {red_apple!r}"
    )
    print("[PASS] core ranking ('red apple'): [('A', 2), ('B', 1)]")

    apple = [(h.doc_id, h.score) for h in retriever.search("apple")]
    assert apple == [("A", 1), ("B", 1)], (
        f"expected [('A', 1), ('B', 1)], got {apple!r}"
    )
    print("[PASS] tie-break ('apple'): [('A', 1), ('B', 1)]")

    ocean = retriever.search("ocean")
    assert ocean == [], f"expected [], got {ocean!r}"
    print("[PASS] zero-overlap ('ocean'): []")

    for empty_query in ("", "   ", "?!."):
        res = retriever.search(empty_query)
        assert res == [], f"expected [] for {empty_query!r}, got {res!r}"
    print("[PASS] empty-token boundary ('', '   ', '?!.'): []")

    try:
        retriever.search(None)  # type: ignore[arg-type]
    except TypeError:
        print("[PASS] invalid query type (None): raised TypeError")
    else:
        raise AssertionError("expected TypeError for query=None, but no error was raised")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)

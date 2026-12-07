#!/usr/bin/env python3
"""Executable contract and 3-configuration verification script for R17-T009."""

from __future__ import annotations

import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    DEFAULT_MIN_CONFIDENCE,
    DEFAULT_MIN_EVIDENCE,
    FIXTURE_CASES,
    compare_configurations,
    route_result,
)


def main() -> int:
    try:
        assert DEFAULT_MIN_CONFIDENCE == 0.8, f"Unexpected default confidence: {DEFAULT_MIN_CONFIDENCE}"
        assert DEFAULT_MIN_EVIDENCE == 2, f"Unexpected default evidence: {DEFAULT_MIN_EVIDENCE}"
        print("[PASS] Default thresholds match contract (0.8, 2)")

        assert route_result(0.85, 2) == "answer", "Expected answer for (0.85, 2)"
        assert route_result(0.8, 2) == "answer", "Expected answer at exact boundary (0.8, 2)"
        print("[PASS] Normal and exact boundary cases route to 'answer'")

        assert route_result(0.79, 2) == "review", "Expected review for (0.79, 2)"
        assert route_result(0.9, 1) == "review", "Expected review for (0.9, 1)"
        assert route_result(0.9, 0) == "review", "Expected review for (0.9, 0)"
        print("[PASS] Low-confidence and insufficient-evidence boundaries route to 'review'")

        for bad_conf, bad_evid in [(-0.01, 2), (1.01, 2), (float("nan"), 2), (0.9, -1)]:
            raised = False
            try:
                route_result(bad_conf, bad_evid)
            except ValueError:
                raised = True
            assert raised, f"Expected ValueError for ({bad_conf!r}, {bad_evid!r})"
        print("[PASS] Invalid scalar inputs raise ValueError")

        summary = compare_configurations(FIXTURE_CASES)
        expected_counts = {
            "permissive": (6, 0),
            "default": (3, 3),
            "strict": (1, 5),
        }
        for name, (exp_ans, exp_rev) in expected_counts.items():
            stats = summary[name]
            assert stats["answer_count"] == exp_ans, f"{name} answer_count mismatch: {stats['answer_count']}"
            assert stats["review_count"] == exp_rev, f"{name} review_count mismatch: {stats['review_count']}"
        assert (
            float(summary["permissive"]["answer_rate"])
            >= float(summary["default"]["answer_rate"])
            >= float(summary["strict"]["answer_rate"])
        ), "Expected monotonic answer_rate trade-off"
        print("[PASS] 3-configuration comparison and monotonic trade-off verified")
        return 0
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

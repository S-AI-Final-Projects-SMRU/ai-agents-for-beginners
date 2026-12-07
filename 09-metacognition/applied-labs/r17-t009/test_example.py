"""Unit tests for the R17-T009 metacognition threshold routing simulation."""

from __future__ import annotations

import subprocess
import sys
import unittest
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


class TestRouteResult(unittest.TestCase):
    """Contract and boundary tests for route_result."""

    def test_defaults(self) -> None:
        self.assertEqual(DEFAULT_MIN_CONFIDENCE, 0.8)
        self.assertEqual(DEFAULT_MIN_EVIDENCE, 2)

    def test_normal_and_exact_boundary_answer(self) -> None:
        self.assertEqual(route_result(0.85, 2), "answer")
        self.assertEqual(route_result(0.8, 2), "answer")

    def test_review_boundaries(self) -> None:
        self.assertEqual(route_result(0.79, 2), "review")
        self.assertEqual(route_result(0.9, 1), "review")
        self.assertEqual(route_result(0.9, 0), "review")

    def test_rejects_invalid_inputs(self) -> None:
        invalid_cases = [
            (-0.01, 2),
            (1.01, 2),
            (float("nan"), 2),
            (0.9, -1),
            (True, 2),
            (0.9, False),
            ("0.9", 2),
            (0.9, 2.5),
        ]
        for confidence, evidence_count in invalid_cases:
            with self.subTest(confidence=confidence, evidence_count=evidence_count):
                with self.assertRaises(ValueError):
                    route_result(confidence, evidence_count)

    def test_rejects_invalid_thresholds(self) -> None:
        invalid_thresholds = [
            (-0.1, 2),
            (1.1, 2),
            (float("nan"), 2),
            (True, 2),
            (0.8, -1),
            (0.8, True),
            (0.8, 1.5),
        ]
        for min_conf, min_evid in invalid_thresholds:
            with self.subTest(min_conf=min_conf, min_evid=min_evid):
                with self.assertRaises(ValueError):
                    route_result(0.85, 2, min_confidence=min_conf, min_evidence=min_evid)


class TestCompareConfigurations(unittest.TestCase):
    """Tests for the 3-configuration comparison and CLI execution."""

    def test_three_config_counts_and_monotonic_tradeoff(self) -> None:
        summary = compare_configurations(FIXTURE_CASES)

        self.assertEqual(list(summary.keys()), ["permissive", "default", "strict"])

        self.assertEqual(summary["permissive"]["answer_count"], 6)
        self.assertEqual(summary["permissive"]["review_count"], 0)
        self.assertAlmostEqual(float(summary["permissive"]["answer_rate"]), 1.0)
        self.assertAlmostEqual(float(summary["permissive"]["review_rate"]), 0.0)

        self.assertEqual(summary["default"]["answer_count"], 3)
        self.assertEqual(summary["default"]["review_count"], 3)
        self.assertAlmostEqual(float(summary["default"]["answer_rate"]), 0.5)
        self.assertAlmostEqual(float(summary["default"]["review_rate"]), 0.5)

        self.assertEqual(summary["strict"]["answer_count"], 1)
        self.assertEqual(summary["strict"]["review_count"], 5)
        self.assertAlmostEqual(float(summary["strict"]["answer_rate"]), 1 / 6)
        self.assertAlmostEqual(float(summary["strict"]["review_rate"]), 5 / 6)

        self.assertGreaterEqual(
            float(summary["permissive"]["answer_rate"]),
            float(summary["default"]["answer_rate"]),
        )
        self.assertGreaterEqual(
            float(summary["default"]["answer_rate"]),
            float(summary["strict"]["answer_rate"]),
        )

    def test_cli_fresh_process(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        self.assertIn("SIMULATION NOTICE:", completed.stdout)
        self.assertIn("C1: confidence=0.95, evidence_count=3 -> answer", completed.stdout)
        self.assertIn("C4: confidence=0.79, evidence_count=2 -> review", completed.stdout)
        self.assertIn("permissive (min_conf=0.6, min_evid=1): answer=6/6 (100.0%), review=0/6 (0.0%)", completed.stdout)
        self.assertIn("default    (min_conf=0.8, min_evid=2): answer=3/6 (50.0%), review=3/6 (50.0%)", completed.stdout)
        self.assertIn("strict     (min_conf=0.9, min_evid=3): answer=1/6 (16.7%), review=5/6 (83.3%)", completed.stdout)


if __name__ == "__main__":
    unittest.main()

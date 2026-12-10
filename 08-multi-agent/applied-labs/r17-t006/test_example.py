"""Unit tests for the R17-T006 multi-agent task dependency validator."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    FIXTURE_PLAN,
    plan_execution_order,
    plan_execution_order_baseline,
    validate_task_dependencies,
    verify_baseline_equivalence,
)


class TestTaskDependencyPlanner(unittest.TestCase):
    """Covers normal, boundary, cycle, unknown-dep, refactored, and CLI paths."""

    def test_normal_linear_chain(self) -> None:
        self.assertEqual(plan_execution_order(FIXTURE_PLAN), ["A", "B", "C"])

    def test_boundary_single_task(self) -> None:
        self.assertEqual(plan_execution_order({"A": []}), ["A"])

    def test_boundary_independent_tasks_sorted_deterministically(self) -> None:
        self.assertEqual(
            plan_execution_order({"C": [], "A": [], "B": []}),
            ["A", "B", "C"],
        )

    def test_boundary_diamond_dag(self) -> None:
        diamond = {"A": [], "B": ["A"], "C": ["A"], "D": ["B", "C"]}
        self.assertEqual(plan_execution_order(diamond), ["A", "B", "C", "D"])

    def test_cycle_two_node_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            plan_execution_order({"A": ["B"], "B": ["A"]})
        self.assertIn("Cycle", str(ctx.exception))

    def test_cycle_self_loop_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            plan_execution_order({"A": ["A"]})
        self.assertIn("Cycle", str(ctx.exception))

    def test_unknown_dependency_names_both_task_and_missing_dep(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            plan_execution_order({"A": [], "B": ["X"]})
        message = str(ctx.exception)
        self.assertIn("B", message)
        self.assertIn("X", message)

    def test_validate_task_dependencies_direct(self) -> None:
        raw = {"A": (), "B": ("A", "A")}
        normalized = validate_task_dependencies(raw)
        self.assertEqual(normalized, {"A": [], "B": ["A"]})
        # Mutating the returned dict must not affect subsequent calls.
        normalized["A"].append("Z")
        self.assertEqual(validate_task_dependencies(raw), {"A": [], "B": ["A"]})

        with self.assertRaises(ValueError) as unknown_ctx:
            validate_task_dependencies({"A": [], "B": ["X"]})
        self.assertIn("B", str(unknown_ctx.exception))
        self.assertIn("X", str(unknown_ctx.exception))

        with self.assertRaises(ValueError):
            validate_task_dependencies({})

    def test_before_after_baseline_equivalence(self) -> None:
        diamond = {"A": [], "B": ["A"], "C": ["A"], "D": ["B", "C"]}
        for fixture in (FIXTURE_PLAN, diamond):
            self.assertEqual(
                plan_execution_order_baseline(fixture),
                plan_execution_order(fixture),
            )
            self.assertEqual(
                verify_baseline_equivalence(fixture),
                (True, plan_execution_order(fixture)),
            )

        for invalid_fixture in (
            {"A": ["B"], "B": ["A"]},
            {"A": [], "B": ["X"]},
        ):
            with self.assertRaises(ValueError) as baseline_ctx:
                plan_execution_order_baseline(invalid_fixture)
            with self.assertRaises(ValueError) as refactored_ctx:
                plan_execution_order(invalid_fixture)
            self.assertEqual(str(baseline_ctx.exception), str(refactored_ctx.exception))

    def test_cli_fresh_process(self) -> None:
        result = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Fixture plan: {'A': [], 'B': ['A'], 'C': ['B']}", result.stdout)
        self.assertIn("Baseline order: ['A', 'B', 'C']", result.stdout)
        self.assertIn("Refactored order: ['A', 'B', 'C']", result.stdout)
        self.assertIn("Equivalence check: equivalent=True, order=['A', 'B', 'C']", result.stdout)
        self.assertIn("Sample cycle rejection (A <-> B):", result.stdout)
        self.assertIn("Sample unknown-dependency rejection (B -> X):", result.stdout)


if __name__ == "__main__":
    unittest.main()

"""Unit tests for the local deterministic task-plan validator (R17-T007)."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import WORKED_FIXTURE, plan_execution_order


class TestPlanExecutionOrder(unittest.TestCase):
    """Regression, boundary, error-handling, and CLI tests."""

    def test_worked_example_regression(self) -> None:
        self.assertEqual(WORKED_FIXTURE, {"A": [], "B": ["A"], "C": ["B"]})
        self.assertEqual(
            plan_execution_order({"A": [], "B": ["A"], "C": ["B"]}),
            ["A", "B", "C"],
        )

    def test_single_independent_task(self) -> None:
        self.assertEqual(plan_execution_order({"A": []}), ["A"])

    def test_multiple_independent_roots_deterministic_order(self) -> None:
        self.assertEqual(
            plan_execution_order({"C": [], "A": [], "B": []}),
            ["A", "B", "C"],
        )

    def test_diamond_dag(self) -> None:
        self.assertEqual(
            plan_execution_order(
                {"A": [], "B": ["A"], "C": ["A"], "D": ["B", "C"]}
            ),
            ["A", "B", "C", "D"],
        )

    def test_two_node_cycle_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            plan_execution_order({"A": ["B"], "B": ["A"]})
        self.assertIn("Cycle", str(ctx.exception))

    def test_self_loop_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            plan_execution_order({"A": ["A"]})
        self.assertIn("Cycle", str(ctx.exception))

    def test_unknown_dependency_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            plan_execution_order({"A": [], "B": ["X"]})
        message = str(ctx.exception)
        self.assertIn("B", message)
        self.assertIn("X", message)

    def test_empty_input_rejected(self) -> None:
        with self.assertRaises(ValueError):
            plan_execution_order({})

    def test_blank_task_id_rejected(self) -> None:
        with self.assertRaises(ValueError):
            plan_execution_order({"": []})

    def test_cli_fresh_process(self) -> None:
        script_path = LAB_DIR / "example.py"
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("['A', 'B', 'C']", result.stdout)
        self.assertIn("Cycle detected involving tasks: ['A', 'B']", result.stdout)
        self.assertIn(
            "Task 'B' depends on unknown task 'X'.",
            result.stdout,
        )


if __name__ == "__main__":
    unittest.main()

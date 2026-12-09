"""Unit tests for Applied Lab R17-T008 (stdlib unittest only)."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    FIXTURE_SEQUENCE,
    StubExecutor,
    evaluate_and_execute,
    run_sequence,
)


class TestPreExecutionValidation(unittest.TestCase):
    """Tests for allowlist, schema validation, refusal trace, and recovery."""

    def test_normal_allowed_read_executes_once(self) -> None:
        executor = StubExecutor()
        outcome = evaluate_and_execute(
            {"tool": "read", "args": {"path": "docs/policy.md"}},
            executor,
        )
        self.assertTrue(outcome["allowed"])
        self.assertTrue(outcome["executed"])
        self.assertEqual(outcome["result"]["status"], "executed")
        self.assertEqual(outcome["result"]["path"], "docs/policy.md")
        self.assertEqual(outcome["result"]["content"], "[mock content of docs/policy.md]")
        self.assertEqual(len(executor.calls), 1)

    def test_unknown_tool_rejected_without_execution(self) -> None:
        executor = StubExecutor()
        outcome = evaluate_and_execute(
            {"tool": "delete", "args": {"path": "docs/policy.md"}},
            executor,
        )
        self.assertFalse(outcome["allowed"])
        self.assertFalse(outcome["executed"])
        self.assertEqual(outcome["error_code"], "UNKNOWN_TOOL")
        self.assertIn("delete", outcome["reason"])
        self.assertEqual(len(executor.calls), 0)

    def test_missing_required_arg_rejected_without_execution(self) -> None:
        executor = StubExecutor()
        outcome = evaluate_and_execute(
            {"tool": "read", "args": {}},
            executor,
        )
        self.assertFalse(outcome["allowed"])
        self.assertFalse(outcome["executed"])
        self.assertEqual(outcome["error_code"], "MISSING_REQUIRED_ARG")
        self.assertIn("path", outcome["reason"])
        self.assertEqual(len(executor.calls), 0)

    def test_boundary_invalid_and_unexpected_args_rejected(self) -> None:
        cases = [
            ({"tool": "read", "args": {"path": "   "}}, "INVALID_ARG_VALUE"),
            ({"tool": "read", "args": {"path": 123}}, "INVALID_ARG_VALUE"),
            ({"tool": "read", "args": {"path": "a.txt", "force": True}}, "UNEXPECTED_ARG"),
        ]
        for action, expected_code in cases:
            with self.subTest(action=action):
                executor = StubExecutor()
                outcome = evaluate_and_execute(action, executor)
                self.assertFalse(outcome["allowed"])
                self.assertFalse(outcome["executed"])
                self.assertEqual(outcome["error_code"], expected_code)
                self.assertEqual(len(executor.calls), 0)

    def test_fixture_sequence_missing_data_error_and_recovery(self) -> None:
        executor = StubExecutor()
        summary = run_sequence(FIXTURE_SEQUENCE, executor=executor)

        steps = summary["steps"]
        self.assertEqual(len(steps), 4)

        # Step 1: normal read
        self.assertTrue(steps[0]["outcome"]["allowed"])
        self.assertTrue(steps[0]["outcome"]["executed"])

        # Step 2: unknown tool
        self.assertFalse(steps[1]["outcome"]["allowed"])
        self.assertEqual(steps[1]["outcome"]["error_code"], "UNKNOWN_TOOL")

        # Step 3: missing required 'path'
        step3_outcome = steps[2]["outcome"]
        self.assertFalse(step3_outcome["allowed"])
        self.assertFalse(step3_outcome["executed"])
        self.assertEqual(step3_outcome["error_code"], "MISSING_REQUIRED_ARG")
        self.assertIn("path", step3_outcome["reason"])

        # Step 4: recovery on valid input
        step4_outcome = steps[3]["outcome"]
        self.assertTrue(step4_outcome["allowed"])
        self.assertTrue(step4_outcome["executed"])
        self.assertEqual(step4_outcome["result"]["path"], "docs/guide.md")

        # Only steps 1 and 4 reach the stub executor
        self.assertEqual(summary["executor_calls"], 2)
        self.assertEqual(len(executor.calls), 2)

    def test_cli_fresh_process_output(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Step 1: tool='read' -> ALLOWED & EXECUTED", proc.stdout)
        self.assertIn("Step 2: tool='delete' -> REJECTED [UNKNOWN_TOOL]", proc.stdout)
        self.assertIn("Step 3: tool='read' -> REJECTED [MISSING_REQUIRED_ARG]", proc.stdout)
        self.assertIn(
            "Step 4: tool='read' -> ALLOWED & EXECUTED (recovery after prior rejection)",
            proc.stdout,
        )
        self.assertIn("Total StubExecutor calls: 2", proc.stdout)


if __name__ == "__main__":
    unittest.main()

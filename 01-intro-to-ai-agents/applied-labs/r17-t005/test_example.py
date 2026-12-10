"""Unit tests for the R17-T005 bounded scripted agent local simulation."""

from __future__ import annotations

import itertools
import subprocess
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    DEFAULT_PLAN,
    MAX_STEPS,
    DeterministicLocalAdapter,
    TraceEntry,
    run_scripted_agent,
)


class ScriptedAgentTests(unittest.TestCase):
    """Verify termination, step-budget bounds, traceability, and adapter decoupling."""

    def test_normal_termination(self) -> None:
        adapter = DeterministicLocalAdapter()
        result = run_scripted_agent(list(DEFAULT_PLAN), adapter)

        self.assertEqual(result.status, "stopped")
        self.assertEqual(result.steps_taken, 3)
        self.assertEqual(adapter.calls, ["inspect", "answer"])
        self.assertEqual(
            result.trace,
            (
                TraceEntry(
                    step=1,
                    action="inspect",
                    output="observed: local fixture state",
                ),
                TraceEntry(
                    step=2,
                    action="answer",
                    output="drafted: deterministic local answer",
                ),
                TraceEntry(step=3, action="stop", output="terminated"),
            ),
        )

    def test_endless_and_overlong_plans_cap_at_max_steps(self) -> None:
        infinite_adapter = DeterministicLocalAdapter()
        infinite_result = run_scripted_agent(
            itertools.repeat("inspect"), infinite_adapter
        )
        self.assertEqual(infinite_result.status, "budget_exceeded")
        self.assertEqual(infinite_result.steps_taken, MAX_STEPS)
        self.assertEqual(len(infinite_adapter.calls), MAX_STEPS)
        self.assertEqual(infinite_adapter.calls, ["inspect", "inspect", "inspect"])

        finite_overlong_adapter = DeterministicLocalAdapter()
        finite_overlong_result = run_scripted_agent(
            ["inspect", "inspect", "inspect", "inspect"],
            finite_overlong_adapter,
        )
        self.assertEqual(finite_overlong_result.status, "budget_exceeded")
        self.assertEqual(finite_overlong_result.steps_taken, MAX_STEPS)
        self.assertEqual(len(finite_overlong_adapter.calls), MAX_STEPS)

    def test_no_tool_called_after_stop(self) -> None:
        mid_stop_adapter = DeterministicLocalAdapter()
        mid_stop_result = run_scripted_agent(
            ["inspect", "stop", "answer"], mid_stop_adapter
        )
        self.assertEqual(mid_stop_result.status, "stopped")
        self.assertEqual(mid_stop_result.steps_taken, 2)
        self.assertEqual(mid_stop_adapter.calls, ["inspect"])

        first_stop_adapter = DeterministicLocalAdapter()
        first_stop_result = run_scripted_agent(["stop", "inspect"], first_stop_adapter)
        self.assertEqual(first_stop_result.status, "stopped")
        self.assertEqual(first_stop_result.steps_taken, 1)
        self.assertEqual(first_stop_adapter.calls, [])

    def test_callable_interface_decoupling(self) -> None:
        custom_adapter = lambda action: f"custom:{action}"  # noqa: E731
        result = run_scripted_agent(["inspect", "answer", "stop"], custom_adapter)

        self.assertEqual(result.status, "stopped")
        self.assertEqual(result.steps_taken, 3)
        self.assertEqual(
            result.trace,
            (
                TraceEntry(step=1, action="inspect", output="custom:inspect"),
                TraceEntry(step=2, action="answer", output="custom:answer"),
                TraceEntry(step=3, action="stop", output="terminated"),
            ),
        )

    def test_plan_exhausted_when_finite_plan_has_no_stop(self) -> None:
        adapter = DeterministicLocalAdapter()
        result = run_scripted_agent(["inspect"], adapter)

        self.assertEqual(result.status, "plan_exhausted")
        self.assertEqual(result.steps_taken, 1)
        self.assertEqual(adapter.calls, ["inspect"])

    def test_boundary_and_invalid_inputs(self) -> None:
        adapter = DeterministicLocalAdapter()

        with self.assertRaises(ValueError):
            run_scripted_agent(DEFAULT_PLAN, adapter, max_steps=0)

        with self.assertRaises(ValueError):
            run_scripted_agent(["delete", "stop"], adapter)

        with self.assertRaises(TypeError):
            run_scripted_agent(DEFAULT_PLAN, "not-callable")  # type: ignore[arg-type]

    def test_cli_fresh_process(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("status='stopped' steps_taken=3", proc.stdout)
        self.assertIn("status='budget_exceeded' steps_taken=3", proc.stdout)
        self.assertIn("status='stopped' steps_taken=2", proc.stdout)
        self.assertIn("adapter.calls=['inspect']", proc.stdout)


if __name__ == "__main__":
    unittest.main()

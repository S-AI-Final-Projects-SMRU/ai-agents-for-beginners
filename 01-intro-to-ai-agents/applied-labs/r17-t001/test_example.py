"""Unit tests for the R17-T001 local scripted agent simulation/mock."""

from __future__ import annotations

import itertools
from pathlib import Path
import subprocess
import sys
import unittest

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    MAX_STEPS,
    MOCK_TOOL_OUTPUTS,
    NORMAL_PLAN,
    AgentRunResult,
    TraceStep,
    run_scripted_agent,
)


class TestScriptedAgentSimulation(unittest.TestCase):
    """Tests covering normal termination, budget cap, stop guard, and boundaries."""

    def test_normal_termination(self) -> None:
        result = run_scripted_agent(["inspect", "answer", "stop"])
        self.assertEqual(
            result,
            AgentRunResult(
                status="stopped",
                steps_taken=3,
                tool_calls=("inspect", "answer"),
                trace=(
                    TraceStep(1, "inspect", MOCK_TOOL_OUTPUTS["inspect"]),
                    TraceStep(2, "answer", MOCK_TOOL_OUTPUTS["answer"]),
                    TraceStep(3, "stop", "terminated"),
                ),
            ),
        )
        self.assertEqual(NORMAL_PLAN, ("inspect", "answer", "stop"))
        self.assertEqual(MAX_STEPS, 3)

    def test_endless_plan_budget_cap_stream(self) -> None:
        result = run_scripted_agent(itertools.repeat("inspect"))
        self.assertEqual(result.status, "budget_exceeded")
        self.assertEqual(result.steps_taken, 3)
        self.assertEqual(len(result.tool_calls), 3)
        self.assertEqual(result.tool_calls, ("inspect", "inspect", "inspect"))
        self.assertEqual(len(result.trace), 3)
        self.assertEqual(
            result.trace,
            (
                TraceStep(1, "inspect", "observed local fixture"),
                TraceStep(2, "inspect", "observed local fixture"),
                TraceStep(3, "inspect", "observed local fixture"),
            ),
        )

    def test_endless_plan_budget_cap_finite_over_budget(self) -> None:
        result = run_scripted_agent(["inspect", "inspect", "inspect", "inspect"])
        self.assertEqual(result.status, "budget_exceeded")
        self.assertEqual(result.steps_taken, 3)
        self.assertEqual(len(result.tool_calls), 3)
        self.assertEqual(len(result.trace), 3)

    def test_no_tool_called_after_stop_mid_plan(self) -> None:
        result = run_scripted_agent(["inspect", "stop", "answer"])
        self.assertEqual(result.status, "stopped")
        self.assertEqual(result.steps_taken, 2)
        self.assertEqual(result.tool_calls, ("inspect",))
        self.assertEqual(
            result.trace,
            (
                TraceStep(1, "inspect", "observed local fixture"),
                TraceStep(2, "stop", "terminated"),
            ),
        )

    def test_no_tool_called_after_immediate_stop(self) -> None:
        result = run_scripted_agent(["stop", "inspect"])
        self.assertEqual(result.status, "stopped")
        self.assertEqual(result.steps_taken, 1)
        self.assertEqual(result.tool_calls, ())
        self.assertEqual(result.trace, (TraceStep(1, "stop", "terminated"),))

    def test_empty_plan_exhausted(self) -> None:
        result = run_scripted_agent([])
        self.assertEqual(result.status, "plan_exhausted")
        self.assertEqual(result.steps_taken, 0)
        self.assertEqual(result.tool_calls, ())
        self.assertEqual(result.trace, ())

    def test_invalid_max_steps_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            run_scripted_agent(["inspect"], max_steps=0)

    def test_unknown_action_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            run_scripted_agent(["delete"])

    def test_cli_fresh_process(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("R17-T001 Local Deterministic Simulation/Mock", proc.stdout)
        self.assertIn(
            "[normal] status='stopped' steps_taken=3 tool_calls=('inspect', 'answer')",
            proc.stdout,
        )
        self.assertIn(
            "[endless_budget] status='budget_exceeded' steps_taken=3 "
            "tool_calls=('inspect', 'inspect', 'inspect')",
            proc.stdout,
        )
        self.assertIn(
            "[post_stop_guard] status='stopped' steps_taken=2 tool_calls=('inspect',)",
            proc.stdout,
        )


if __name__ == "__main__":
    unittest.main()

"""Applied verification script for the R17-T001 local scripted agent mock."""

from __future__ import annotations

import itertools
from pathlib import Path
import sys

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import TraceStep, run_scripted_agent  # noqa: E402


def main() -> None:
    """Verify normal termination, endless budget cap, and post-stop guard."""
    normal = run_scripted_agent(["inspect", "answer", "stop"])
    assert normal.status == "stopped", f"expected 'stopped', got {normal.status!r}"
    assert normal.steps_taken == 3, f"expected 3 steps, got {normal.steps_taken}"
    assert normal.tool_calls == (
        "inspect",
        "answer",
    ), f"unexpected tool_calls: {normal.tool_calls!r}"
    assert normal.trace == (
        TraceStep(1, "inspect", "observed local fixture"),
        TraceStep(2, "answer", "generated local answer"),
        TraceStep(3, "stop", "terminated"),
    ), f"unexpected trace: {normal.trace!r}"
    print("[PASS] normal termination: stopped in 3 steps with 2 mock tool calls")

    endless = run_scripted_agent(itertools.repeat("inspect"))
    assert endless.status == "budget_exceeded", (
        f"expected 'budget_exceeded', got {endless.status!r}"
    )
    assert endless.steps_taken == 3, f"expected 3 steps, got {endless.steps_taken}"
    assert endless.tool_calls == (
        "inspect",
        "inspect",
        "inspect",
    ), f"unexpected tool_calls: {endless.tool_calls!r}"
    assert len(endless.trace) == 3, f"expected 3 trace steps, got {len(endless.trace)}"
    print("[PASS] endless plan cap: halted at 3 steps with budget_exceeded")

    guarded = run_scripted_agent(["inspect", "stop", "answer"])
    assert guarded.status == "stopped", f"expected 'stopped', got {guarded.status!r}"
    assert guarded.steps_taken == 2, f"expected 2 steps, got {guarded.steps_taken}"
    assert guarded.tool_calls == (
        "inspect",
    ), f"expected only ('inspect',), got {guarded.tool_calls!r}"
    assert len(guarded.trace) == 2, f"expected 2 trace steps, got {len(guarded.trace)}"
    print("[PASS] post-stop guard: zero mock tool calls executed after 'stop'")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)

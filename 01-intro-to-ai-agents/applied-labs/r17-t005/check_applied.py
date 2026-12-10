#!/usr/bin/env python3
"""Executable applied-lab check script for R17-T005 (stdlib local simulation)."""

from __future__ import annotations

import itertools
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    DEFAULT_PLAN,
    MAX_STEPS,
    DeterministicLocalAdapter,
    run_scripted_agent,
)


def main() -> int:
    # 1. Normal termination on [inspect, answer, stop]
    normal_adapter = DeterministicLocalAdapter()
    normal_result = run_scripted_agent(DEFAULT_PLAN, normal_adapter)
    assert normal_result.status == "stopped", normal_result
    assert normal_result.steps_taken == 3, normal_result
    assert normal_adapter.calls == ["inspect", "answer"], normal_adapter.calls
    print("[PASS] normal termination: [inspect, answer, stop] -> stopped in 3 steps")

    # 2. Endless plan capped at MAX_STEPS (3) with budget_exceeded
    endless_adapter = DeterministicLocalAdapter()
    endless_result = run_scripted_agent(itertools.repeat("inspect"), endless_adapter)
    assert endless_result.status == "budget_exceeded", endless_result
    assert endless_result.steps_taken == MAX_STEPS, endless_result
    assert endless_adapter.calls == ["inspect", "inspect", "inspect"], endless_adapter.calls
    print("[PASS] endless plan cap: stopped at 3 steps with status='budget_exceeded'")

    # 3. Zero tool calls after stop
    post_stop_adapter = DeterministicLocalAdapter()
    post_stop_result = run_scripted_agent(["inspect", "stop", "answer"], post_stop_adapter)
    assert post_stop_result.status == "stopped", post_stop_result
    assert post_stop_result.steps_taken == 2, post_stop_result
    assert post_stop_adapter.calls == ["inspect"], post_stop_adapter.calls
    print("[PASS] post-stop guard: zero tool calls executed after 'stop'")

    # 4. Callable interface swapping with a custom local adapter
    recorded: list[str] = []

    def custom_adapter(action: str) -> str:
        recorded.append(action)
        return f"custom:{action}"

    custom_result = run_scripted_agent(["inspect", "answer", "stop"], custom_adapter)
    assert custom_result.status == "stopped", custom_result
    assert custom_result.steps_taken == 3, custom_result
    assert recorded == ["inspect", "answer"], recorded
    assert [entry.output for entry in custom_result.trace] == [
        "custom:inspect",
        "custom:answer",
        "terminated",
    ], custom_result.trace
    print("[PASS] callable interface swap: custom local adapter executed identically")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        raise SystemExit(1)

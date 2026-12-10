"""Bounded scripted agent simulation using a deterministic local callable adapter.

This module is a deterministic local simulation/mock using only the Python
standard library. It does not invoke any LLM, cloud API, network service, or GPU.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable
from dataclasses import dataclass

MAX_STEPS = 3
ToolAdapter = Callable[[str], str]
DEFAULT_PLAN: tuple[str, ...] = ("inspect", "answer", "stop")

_DEFAULT_RESPONSES: dict[str, str] = {
    "inspect": "observed: local fixture state",
    "answer": "drafted: deterministic local answer",
}


class DeterministicLocalAdapter:
    """Deterministic local mock tool adapter that records every action invoked."""

    def __init__(self, responses: dict[str, str] | None = None) -> None:
        self._responses: dict[str, str] = dict(
            _DEFAULT_RESPONSES if responses is None else responses
        )
        self.calls: list[str] = []

    def __call__(self, action: str) -> str:
        """Record the action and return a deterministic fixture output."""
        self.calls.append(action)
        if action not in self._responses:
            raise ValueError(f"Unsupported tool action: {action!r}")
        return self._responses[action]


@dataclass(frozen=True)
class TraceEntry:
    """Immutable record of one step executed by the scripted agent loop."""

    step: int
    action: str
    output: str


@dataclass(frozen=True)
class AgentRunResult:
    """Summary of a bounded scripted agent run."""

    status: str
    steps_taken: int
    trace: tuple[TraceEntry, ...]


def run_scripted_agent(
    plan: Iterable[str],
    tool_adapter: ToolAdapter,
    max_steps: int = MAX_STEPS,
) -> AgentRunResult:
    """Execute a scripted action plan up to ``max_steps`` with explicit stop handling."""
    if isinstance(max_steps, bool) or max_steps < 1:
        raise ValueError(f"max_steps must be >= 1, got {max_steps!r}")
    if not callable(tool_adapter):
        raise TypeError("tool_adapter must be callable")

    trace: list[TraceEntry] = []

    for step, action in enumerate(plan, start=1):
        if action == "stop":
            trace.append(TraceEntry(step=step, action="stop", output="terminated"))
            return AgentRunResult(
                status="stopped",
                steps_taken=step,
                trace=tuple(trace),
            )

        output = tool_adapter(action)
        trace.append(TraceEntry(step=step, action=action, output=output))

        if step == max_steps:
            return AgentRunResult(
                status="budget_exceeded",
                steps_taken=step,
                trace=tuple(trace),
            )

    return AgentRunResult(
        status="plan_exhausted",
        steps_taken=len(trace),
        trace=tuple(trace),
    )


def _format_run(label: str, result: AgentRunResult, calls: list[str]) -> str:
    """Format a run result and recorded adapter calls for CLI inspection."""
    trace_str = ", ".join(
        f"({entry.step}: {entry.action} -> {entry.output!r})"
        for entry in result.trace
    )
    return (
        f"[{label}] status={result.status!r} "
        f"steps_taken={result.steps_taken} "
        f"adapter.calls={calls!r} "
        f"trace=[{trace_str}]"
    )


if __name__ == "__main__":
    print("R17-T005 Deterministic Local Simulation (no LLM, no network, stdlib only)")

    normal_adapter = DeterministicLocalAdapter()
    normal_result = run_scripted_agent(DEFAULT_PLAN, normal_adapter)
    print(_format_run("normal", normal_result, normal_adapter.calls))

    endless_adapter = DeterministicLocalAdapter()
    endless_result = run_scripted_agent(itertools.repeat("inspect"), endless_adapter)
    print(_format_run("endless_budget", endless_result, endless_adapter.calls))

    post_stop_adapter = DeterministicLocalAdapter()
    post_stop_result = run_scripted_agent(
        ["inspect", "stop", "answer"], post_stop_adapter
    )
    print(_format_run("post_stop_guard", post_stop_result, post_stop_adapter.calls))

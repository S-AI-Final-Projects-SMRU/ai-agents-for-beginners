"""Minimal local deterministic simulation of a scripted agent loop.

Simulation / Mock Notice:
    This module implements a local deterministic simulation/mock using the Python
    standard library only. It replays a scripted action plan against fixed
    in-memory mock tool outputs (`MOCK_TOOL_OUTPUTS`). It does NOT call any
    LLM, cloud service, external API, or GPU hardware.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import itertools

MAX_STEPS: int = 3
NORMAL_PLAN: tuple[str, ...] = ("inspect", "answer", "stop")
MOCK_TOOL_OUTPUTS: dict[str, str] = {
    "inspect": "observed local fixture",
    "answer": "generated local answer",
}


@dataclass(frozen=True)
class TraceStep:
    """Single recorded step in a simulated agent execution trace."""

    step: int
    action: str
    outcome: str


@dataclass(frozen=True)
class AgentRunResult:
    """Structured outcome returned by a simulated scripted agent run."""

    status: str
    steps_taken: int
    tool_calls: tuple[str, ...]
    trace: tuple[TraceStep, ...]


def run_scripted_agent(
    plan: Iterable[str],
    max_steps: int = MAX_STEPS,
) -> AgentRunResult:
    """Run a scripted action plan up to a hard step budget.

    Args:
        plan: Iterable of scripted action names (e.g., ``"inspect"``,
            ``"answer"``, or ``"stop"``).
        max_steps: Maximum number of steps allowed before halting with
            ``"budget_exceeded"``. Must be at least 1.

    Returns:
        An ``AgentRunResult`` capturing termination status, step count,
        recorded mock tool calls, and the step-by-step execution trace.

    Raises:
        ValueError: If ``max_steps < 1`` or if an unknown action is encountered.
    """
    if isinstance(max_steps, bool) or max_steps < 1:
        raise ValueError(f"max_steps must be >= 1, got {max_steps!r}")

    tool_calls: list[str] = []
    trace: list[TraceStep] = []

    for step, action in enumerate(plan, start=1):
        if action == "stop":
            trace.append(TraceStep(step=step, action="stop", outcome="terminated"))
            return AgentRunResult(
                status="stopped",
                steps_taken=step,
                tool_calls=tuple(tool_calls),
                trace=tuple(trace),
            )

        if action not in MOCK_TOOL_OUTPUTS:
            raise ValueError(f"Unknown action: {action!r}")

        mock_output = MOCK_TOOL_OUTPUTS[action]
        tool_calls.append(action)
        trace.append(TraceStep(step=step, action=action, outcome=mock_output))

        if step == max_steps:
            return AgentRunResult(
                status="budget_exceeded",
                steps_taken=step,
                tool_calls=tuple(tool_calls),
                trace=tuple(trace),
            )

    return AgentRunResult(
        status="plan_exhausted",
        steps_taken=len(trace),
        tool_calls=tuple(tool_calls),
        trace=tuple(trace),
    )


def _format_trace(trace: tuple[TraceStep, ...]) -> str:
    """Format trace steps as a compact single-line summary."""
    parts = [f"({s.step}: {s.action} -> {s.outcome!r})" for s in trace]
    return "[" + ", ".join(parts) + "]"


def _print_scenario(label: str, result: AgentRunResult) -> None:
    """Print one simulated scenario result."""
    print(
        f"[{label}] status={result.status!r} steps_taken={result.steps_taken} "
        f"tool_calls={result.tool_calls!r} trace={_format_trace(result.trace)}"
    )


def main() -> None:
    """Run and print the three standard local simulation scenarios."""
    print(
        "R17-T001 Local Deterministic Simulation/Mock "
        "(stdlib only; no LLM, cloud API, or GPU)"
    )
    _print_scenario("normal", run_scripted_agent(list(NORMAL_PLAN)))
    _print_scenario("endless_budget", run_scripted_agent(itertools.repeat("inspect")))
    _print_scenario(
        "post_stop_guard", run_scripted_agent(["inspect", "stop", "answer"])
    )


if __name__ == "__main__":
    main()

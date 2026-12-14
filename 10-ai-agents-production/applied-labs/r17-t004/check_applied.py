"""Applied verification script for R17-T004 local trace aggregator."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import sys

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import FIXTURE_EVENTS, aggregate_traces, verify_state_invariants  # noqa: E402


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    try:
        result = aggregate_traces(FIXTURE_EVENTS)
        summaries = result.summaries

        _check("A" in summaries, "missing summary for request A")
        a = summaries["A"]
        _check(
            a.duration_ms == 12 and a.tool_call_count == 2 and a.status == "success",
            f"unexpected summary for A: {a}",
        )
        print("[PASS] Request A: duration_ms=12, tool_call_count=2, status=success")

        _check("B" in summaries, "missing summary for request B")
        b = summaries["B"]
        _check(
            b.duration_ms == 7 and b.tool_call_count == 1 and b.status == "failure",
            f"unexpected summary for B: {b}",
        )
        print("[PASS] Request B: duration_ms=7, tool_call_count=1, status=failure")

        _check("C" in summaries, "missing summary for request C")
        c = summaries["C"]
        _check(
            c.duration_ms is None
            and c.duration_ms != 0
            and c.tool_call_count == 1
            and c.status == "incomplete",
            f"unexpected summary for C: {c}",
        )
        print("[PASS] Request C: duration_ms=None (!= 0), tool_call_count=1, status=incomplete")

        prompts = [str(ev["prompt"]) for ev in FIXTURE_EVENTS if "prompt" in ev]
        snapshot_text = "\n".join(repr(asdict(s)) for s in result.intermediate_states)
        summary_text = "\n".join(repr(asdict(s)) for s in summaries.values())
        for prompt in prompts:
            _check(prompt not in snapshot_text, "prompt leaked into intermediate snapshot")
            _check(prompt not in summary_text, "prompt leaked into final summary")
        print(f"[PASS] Prompt redaction: {len(prompts)} raw prompts discarded from snapshots and summaries")

        verify_state_invariants(result, len(FIXTURE_EVENTS))
        print(
            "[PASS] State invariants: "
            f"{len(result.intermediate_states)} snapshots == {len(FIXTURE_EVENTS)} events, "
            "monotonic tool_call_count, exact last-snapshot derivation, incomplete duration_ms is None"
        )
        return 0
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

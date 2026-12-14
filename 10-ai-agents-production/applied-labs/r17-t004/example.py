"""Local simulation/mock of a production trace aggregator (Python stdlib only).

This module simulates aggregating span-like agent lifecycle events by
correlation ID (`request_id`), redacting raw `"prompt"` payloads, recording an
immutable intermediate snapshot after every event, and verifying step-by-step
state invariants.

Simulation/Mock Notice:
    This is a deterministic, in-memory local simulation using synthetic fixture
    events. It makes no claims about real hardware, cloud services, or model
    performance.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

VALID_EVENT_TYPES = frozenset({"start", "tool_call", "end"})
VALID_END_STATUSES = frozenset({"success", "failure"})

FIXTURE_EVENTS: tuple[dict[str, object], ...] = (
    {
        "request_id": "A",
        "event_type": "start",
        "timestamp_ms": 100,
        "prompt": "SENSITIVE_PROMPT_A: Summarize Q4 expense report for Alice",
    },
    {"request_id": "A", "event_type": "tool_call", "timestamp_ms": 103},
    {"request_id": "A", "event_type": "tool_call", "timestamp_ms": 108},
    {
        "request_id": "A",
        "event_type": "end",
        "timestamp_ms": 112,
        "status": "success",
    },
    {
        "request_id": "B",
        "event_type": "start",
        "timestamp_ms": 200,
        "prompt": "SENSITIVE_PROMPT_B: Fetch weather alert for Bob",
    },
    {"request_id": "B", "event_type": "tool_call", "timestamp_ms": 204},
    {
        "request_id": "B",
        "event_type": "end",
        "timestamp_ms": 207,
        "status": "failure",
    },
    {
        "request_id": "C",
        "event_type": "start",
        "timestamp_ms": 300,
        "prompt": "SENSITIVE_PROMPT_C: Draft approval email for Carol",
    },
    {"request_id": "C", "event_type": "tool_call", "timestamp_ms": 305},
)


@dataclass(frozen=True)
class RequestSummary:
    """Immutable per-request trace summary (prompt payloads excluded)."""

    request_id: str
    start_ms: int
    end_ms: int | None
    duration_ms: int | None
    tool_call_count: int
    status: str


@dataclass(frozen=True)
class TraceSnapshot:
    """Immutable intermediate aggregation state recorded after one event."""

    step: int
    event_request_id: str
    event_type: str
    timestamp_ms: int
    summaries: tuple[RequestSummary, ...]

    def summary_map(self) -> dict[str, RequestSummary]:
        """Return a mapping of request_id to RequestSummary for this snapshot."""
        return {summary.request_id: summary for summary in self.summaries}


@dataclass(frozen=True)
class AggregationResult:
    """Complete trace aggregation output with step snapshots and final summaries."""

    intermediate_states: tuple[TraceSnapshot, ...]
    summaries: Mapping[str, RequestSummary]


def _validate_event(event: object, step: int) -> tuple[str, str, int]:
    """Validate common event fields; ignore any raw prompt field."""
    if not isinstance(event, Mapping):
        raise ValueError(f"step {step}: event must be a mapping")

    req_id = event.get("request_id")
    if not isinstance(req_id, str) or not req_id.strip():
        raise ValueError(f"step {step}: request_id must be a non-empty string")

    event_type = event.get("event_type")
    if not isinstance(event_type, str) or event_type not in VALID_EVENT_TYPES:
        raise ValueError(f"step {step}: invalid event_type {event_type!r}")

    timestamp_ms = event.get("timestamp_ms")
    if (
        not isinstance(timestamp_ms, int)
        or isinstance(timestamp_ms, bool)
        or timestamp_ms < 0
    ):
        raise ValueError(
            f"step {step}: timestamp_ms must be a non-negative integer, got {timestamp_ms!r}"
        )

    return req_id, event_type, timestamp_ms


def aggregate_traces(events: Iterable[Mapping[str, object]]) -> AggregationResult:
    """Aggregate lifecycle events by request_id with prompt redaction and step snapshots.

    Any `"prompt"` field on incoming events is discarded immediately and never
    stored in intermediate snapshots or final summaries.
    """
    current: dict[str, RequestSummary] = {}
    last_timestamps: dict[str, int] = {}
    snapshots: list[TraceSnapshot] = []

    for step, event in enumerate(events, start=1):
        req_id, event_type, ts = _validate_event(event, step)

        if event_type == "start":
            if req_id in current:
                raise ValueError(f"step {step}: duplicate start for request_id={req_id!r}")
            current[req_id] = RequestSummary(
                request_id=req_id,
                start_ms=ts,
                end_ms=None,
                duration_ms=None,
                tool_call_count=0,
                status="incomplete",
            )
            last_timestamps[req_id] = ts
        else:
            if req_id not in current:
                raise ValueError(
                    f"step {step}: {event_type} before start for request_id={req_id!r}"
                )
            prev = current[req_id]
            if prev.status != "incomplete":
                raise ValueError(
                    f"step {step}: {event_type} after end for request_id={req_id!r}"
                )
            if ts < prev.start_ms or ts < last_timestamps[req_id]:
                raise ValueError(
                    f"step {step}: inverted timestamp {ts} < {last_timestamps[req_id]} "
                    f"(start={prev.start_ms}) for request_id={req_id!r}"
                )

            if event_type == "tool_call":
                current[req_id] = RequestSummary(
                    request_id=req_id,
                    start_ms=prev.start_ms,
                    end_ms=None,
                    duration_ms=None,
                    tool_call_count=prev.tool_call_count + 1,
                    status="incomplete",
                )
            else:
                end_status = event.get("status")
                if not isinstance(end_status, str) or end_status not in VALID_END_STATUSES:
                    raise ValueError(
                        f"step {step}: invalid end status {end_status!r} for request_id={req_id!r}"
                    )
                current[req_id] = RequestSummary(
                    request_id=req_id,
                    start_ms=prev.start_ms,
                    end_ms=ts,
                    duration_ms=ts - prev.start_ms,
                    tool_call_count=prev.tool_call_count,
                    status=end_status,
                )
            last_timestamps[req_id] = ts

        snapshots.append(
            TraceSnapshot(
                step=step,
                event_request_id=req_id,
                event_type=event_type,
                timestamp_ms=ts,
                summaries=tuple(current.values()),
            )
        )

    return AggregationResult(
        intermediate_states=tuple(snapshots),
        summaries=MappingProxyType(dict(current)),
    )


def _require(condition: bool, message: str) -> None:
    """Raise AssertionError when an invariant fails (safe even under -O)."""
    if not condition:
        raise AssertionError(message)


def verify_state_invariants(result: AggregationResult, expected_event_count: int) -> bool:
    """Verify snapshot count, monotonic tool_call_count, summary derivation, and incomplete duration."""
    _require(
        len(result.intermediate_states) == expected_event_count,
        f"expected {expected_event_count} intermediate states, got {len(result.intermediate_states)}",
    )

    prev_tool_counts: dict[str, int] = {}
    prev_starts: dict[str, int] = {}

    for expected_step, snapshot in enumerate(result.intermediate_states, start=1):
        _require(
            snapshot.step == expected_step,
            f"snapshot step mismatch: expected {expected_step}, got {snapshot.step}",
        )
        _require(not hasattr(snapshot, "prompt"), "snapshot leaked prompt attribute")

        for summary in snapshot.summaries:
            _require(not hasattr(summary, "prompt"), "summary leaked prompt attribute")
            req_id = summary.request_id
            if req_id in prev_tool_counts:
                _require(
                    summary.tool_call_count >= prev_tool_counts[req_id],
                    f"tool_call_count decreased for {req_id}: "
                    f"{prev_tool_counts[req_id]} -> {summary.tool_call_count}",
                )
                _require(
                    summary.start_ms == prev_starts[req_id],
                    f"start_ms changed for {req_id}",
                )
            else:
                _require(
                    summary.tool_call_count >= 0,
                    f"negative tool_call_count for {req_id}",
                )

            prev_tool_counts[req_id] = summary.tool_call_count
            prev_starts[req_id] = summary.start_ms

            if summary.status == "incomplete":
                _require(
                    summary.duration_ms is None,
                    f"incomplete trace {req_id} must have duration_ms=None, got {summary.duration_ms!r}",
                )
                _require(
                    summary.end_ms is None,
                    f"incomplete trace {req_id} must have end_ms=None, got {summary.end_ms!r}",
                )
            else:
                _require(
                    summary.status in VALID_END_STATUSES,
                    f"unexpected completed status {summary.status!r} for {req_id}",
                )
                _require(
                    summary.end_ms is not None and summary.duration_ms is not None,
                    f"completed trace {req_id} missing end_ms or duration_ms",
                )
                _require(
                    summary.duration_ms == summary.end_ms - summary.start_ms,
                    f"duration_ms mismatch for {req_id}",
                )

    if expected_event_count == 0:
        _require(
            len(result.summaries) == 0,
            f"expected 0 final summaries for 0 events, got {len(result.summaries)}",
        )
    else:
        last_snapshot_map = result.intermediate_states[-1].summary_map()
        _require(
            dict(result.summaries) == last_snapshot_map,
            "final summaries do not exactly match the last intermediate snapshot",
        )

    return True


def _format_summary(summary: RequestSummary) -> str:
    """Format a RequestSummary concisely for CLI output."""
    return (
        f"{summary.request_id}: status={summary.status}, "
        f"duration_ms={summary.duration_ms}, "
        f"tool_call_count={summary.tool_call_count}, "
        f"start_ms={summary.start_ms}, end_ms={summary.end_ms}"
    )


def main() -> int:
    """Run the local trace aggregator simulation on FIXTURE_EVENTS."""
    print("R17-T004 Local Trace Aggregator Simulation (stdlib-only mock; no real services)")
    result = aggregate_traces(FIXTURE_EVENTS)
    verify_state_invariants(result, len(FIXTURE_EVENTS))

    print("\nStep Snapshots:")
    for snapshot in result.intermediate_states:
        state_str = " | ".join(
            f"{s.request_id}(status={s.status}, tools={s.tool_call_count}, dur={s.duration_ms})"
            for s in snapshot.summaries
        )
        print(
            f"  Step {snapshot.step}: "
            f"[{snapshot.event_request_id}:{snapshot.event_type}@{snapshot.timestamp_ms}] -> {state_str}"
        )

    print("\nFinal Summaries:")
    for req_id in ("A", "B", "C"):
        print(f"  {_format_summary(result.summaries[req_id])}")

    print(
        "\nInvariants: PASS "
        f"({len(result.intermediate_states)} snapshots == {len(FIXTURE_EVENTS)} events, "
        "monotonic tool_call_count, final summaries derived from last snapshot, "
        "incomplete duration_ms=None, prompts redacted)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

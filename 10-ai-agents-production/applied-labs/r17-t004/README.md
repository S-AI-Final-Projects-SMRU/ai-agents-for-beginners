# Applied Lab R17-T004: Local Trace Aggregator with Step Snapshots and Invariants

> **Simulation / Mock Notice:** This lab is a **Python standard-library-only local simulation/mock**. It operates purely on synthetic in-memory event dictionaries (`FIXTURE_EVENTS`) and makes no claims about real hardware, cloud services, external observability backends, or model performance.

## Lesson Tie-In

This lab reinforces core concepts from [Lesson 10: AI Agents in Production: Observability & Evaluation](../../README.md):

- **Correlation IDs (`request_id`) & Traces/Spans:** Groups lifecycle events (`start`, `tool_call`, `end`) into per-request traces (`RequestSummary`).
- **Key Metrics:** Computes per-request latency (`duration_ms`), tool invocation count (`tool_call_count`), and completion outcome (`status` = `"success"`, `"failure"`, or `"incomplete"`).
- **Incomplete Traces:** Preserves `duration_ms=None` (explicitly distinct from `0`) when a request starts without a matching `end` event.
- **Trust, Safety, and Compliance (Prompt Redaction):** Discards raw `"prompt"` strings on `start` events immediately so sensitive prompt content never appears in intermediate snapshots or final summaries.

## Simplification Limits

- Uses a deterministic in-memory tuple of synthetic events rather than live OpenTelemetry, Langfuse, or Microsoft Foundry collectors.
- Assumes single-stream causal timestamps per `request_id` (`start <= tool_call <= end`) and integer millisecond timestamps (`timestamp_ms >= 0`).
- Does not model token counts, model costs, nested sub-spans, or distributed clock skew.
- Invalid event shapes, missing `start` events, or inverted timestamps (`end < start` or out-of-order `timestamp_ms`) raise `ValueError`.

## Intermediate-State Invariants

`aggregate_traces(events)` records an immutable `TraceSnapshot` after every single event, and `verify_state_invariants(result, len(events))` enforces:

1. **One snapshot per event:** `len(result.intermediate_states) == len(events)` with sequential 1-based `step` indices.
2. **Monotonic tool counts:** For each `request_id`, `tool_call_count` is monotonically non-decreasing across all snapshots (and `start_ms` never mutates).
3. **Exact last-snapshot derivation:** `dict(result.summaries)` equals `result.intermediate_states[-1].summary_map()` (or `{}` when `events` is empty).
4. **Explicit incomplete duration:** Any trace with `status == "incomplete"` has `duration_ms is None` and `end_ms is None` (never `0`).
5. **Prompt redaction & immutability:** Neither `TraceSnapshot` nor `RequestSummary` stores `"prompt"` fields, and all returned dataclasses and summary mappings (`MappingProxyType`) are immutable.

## Fixture (`FIXTURE_EVENTS`)

Each `start` event includes a `"prompt"` string to prove redaction:

| Request | Events | Expected Summary |
| --- | --- | --- |
| `A` | `start@100` (with `"prompt"`), `tool_call@103`, `tool_call@108`, `end@112` (`status="success"`) | `duration_ms=12`, `tool_call_count=2`, `status="success"` |
| `B` | `start@200` (with `"prompt"`), `tool_call@204`, `end@207` (`status="failure"`) | `duration_ms=7`, `tool_call_count=1`, `status="failure"` |
| `C` | `start@300` (with `"prompt"`), `tool_call@305`, no `end` | `duration_ms=None`, `tool_call_count=1`, `status="incomplete"` |

## Invocation Commands

Run from the repository root:

```bash
python3 10-ai-agents-production/applied-labs/r17-t004/example.py
python3 -m unittest discover -s 10-ai-agents-production/applied-labs/r17-t004 -p "test_*.py" -v
python3 10-ai-agents-production/applied-labs/r17-t004/check_applied.py
```

## Expected Outputs

### `example.py`

```text
R17-T004 Local Trace Aggregator Simulation (stdlib-only mock; no real services)

Step Snapshots:
  Step 1: [A:start@100] -> A(status=incomplete, tools=0, dur=None)
  Step 2: [A:tool_call@103] -> A(status=incomplete, tools=1, dur=None)
  Step 3: [A:tool_call@108] -> A(status=incomplete, tools=2, dur=None)
  Step 4: [A:end@112] -> A(status=success, tools=2, dur=12)
  Step 5: [B:start@200] -> A(status=success, tools=2, dur=12) | B(status=incomplete, tools=0, dur=None)
  Step 6: [B:tool_call@204] -> A(status=success, tools=2, dur=12) | B(status=incomplete, tools=1, dur=None)
  Step 7: [B:end@207] -> A(status=success, tools=2, dur=12) | B(status=failure, tools=1, dur=7)
  Step 8: [C:start@300] -> A(status=success, tools=2, dur=12) | B(status=failure, tools=1, dur=7) | C(status=incomplete, tools=0, dur=None)
  Step 9: [C:tool_call@305] -> A(status=success, tools=2, dur=12) | B(status=failure, tools=1, dur=7) | C(status=incomplete, tools=1, dur=None)

Final Summaries:
  A: status=success, duration_ms=12, tool_call_count=2, start_ms=100, end_ms=112
  B: status=failure, duration_ms=7, tool_call_count=1, start_ms=200, end_ms=207
  C: status=incomplete, duration_ms=None, tool_call_count=1, start_ms=300, end_ms=None

Invariants: PASS (9 snapshots == 9 events, monotonic tool_call_count, final summaries derived from last snapshot, incomplete duration_ms=None, prompts redacted)
```

### `unittest`

```text
test_boundary_empty_input (test_example.TraceAggregatorTests.test_boundary_empty_input) ... ok
test_boundary_zero_ms_completed_trace (test_example.TraceAggregatorTests.test_boundary_zero_ms_completed_trace) ... ok
test_error_invalid_events (test_example.TraceAggregatorTests.test_error_invalid_events) ... ok
test_error_inverted_timestamps (test_example.TraceAggregatorTests.test_error_inverted_timestamps) ... ok
test_error_missing_start (test_example.TraceAggregatorTests.test_error_missing_start) ... ok
test_fixture_summaries_abc (test_example.TraceAggregatorTests.test_fixture_summaries_abc) ... ok
test_fresh_process_cli_execution (test_example.TraceAggregatorTests.test_fresh_process_cli_execution) ... ok
test_step_by_step_invariants_and_immutability (test_example.TraceAggregatorTests.test_step_by_step_invariants_and_immutability) ... ok
test_verify_state_invariants_rejects_broken_result (test_example.TraceAggregatorTests.test_verify_state_invariants_rejects_broken_result) ... ok
test_zero_prompt_leakage_in_snapshots_and_summaries (test_example.TraceAggregatorTests.test_zero_prompt_leakage_in_snapshots_and_summaries) ... ok

----------------------------------------------------------------------
Ran 10 tests in ...s

OK
```

### `check_applied.py`

```text
[PASS] Request A: duration_ms=12, tool_call_count=2, status=success
[PASS] Request B: duration_ms=7, tool_call_count=1, status=failure
[PASS] Request C: duration_ms=None (!= 0), tool_call_count=1, status=incomplete
[PASS] Prompt redaction: 3 raw prompts discarded from snapshots and summaries
[PASS] State invariants: 9 snapshots == 9 events, monotonic tool_call_count, exact last-snapshot derivation, incomplete duration_ms is None
```

"""Unit tests for R17-T004 local trace aggregator simulation."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, asdict
from pathlib import Path
import subprocess
import sys
import unittest

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    FIXTURE_EVENTS,
    AggregationResult,
    RequestSummary,
    TraceSnapshot,
    aggregate_traces,
    verify_state_invariants,
)


class TraceAggregatorTests(unittest.TestCase):
    def test_fixture_summaries_abc(self) -> None:
        result = aggregate_traces(FIXTURE_EVENTS)
        self.assertEqual(set(result.summaries.keys()), {"A", "B", "C"})

        summary_a = result.summaries["A"]
        self.assertEqual(summary_a.start_ms, 100)
        self.assertEqual(summary_a.end_ms, 112)
        self.assertEqual(summary_a.duration_ms, 12)
        self.assertEqual(summary_a.tool_call_count, 2)
        self.assertEqual(summary_a.status, "success")

        summary_b = result.summaries["B"]
        self.assertEqual(summary_b.start_ms, 200)
        self.assertEqual(summary_b.end_ms, 207)
        self.assertEqual(summary_b.duration_ms, 7)
        self.assertEqual(summary_b.tool_call_count, 1)
        self.assertEqual(summary_b.status, "failure")

        summary_c = result.summaries["C"]
        self.assertEqual(summary_c.start_ms, 300)
        self.assertIsNone(summary_c.end_ms)
        self.assertIsNone(summary_c.duration_ms)
        self.assertNotEqual(summary_c.duration_ms, 0)
        self.assertEqual(summary_c.tool_call_count, 1)
        self.assertEqual(summary_c.status, "incomplete")

    def test_zero_prompt_leakage_in_snapshots_and_summaries(self) -> None:
        prompt_values = [
            str(event["prompt"])
            for event in FIXTURE_EVENTS
            if "prompt" in event
        ]
        self.assertEqual(len(prompt_values), 3)

        result = aggregate_traces(FIXTURE_EVENTS)
        serialized_snapshots = "\n".join(
            f"{repr(snap)} {asdict(snap)}" for snap in result.intermediate_states
        )
        serialized_summaries = "\n".join(
            f"{repr(summary)} {asdict(summary)}"
            for summary in result.summaries.values()
        )

        for prompt_text in prompt_values:
            self.assertNotIn(prompt_text, serialized_snapshots)
            self.assertNotIn(prompt_text, serialized_summaries)
            prefix = prompt_text.split(":", 1)[0]
            self.assertNotIn(prefix, serialized_snapshots)
            self.assertNotIn(prefix, serialized_summaries)

        sentinel_events = [
            {
                "request_id": "Z",
                "event_type": "start",
                "timestamp_ms": 10,
                "prompt": "ULTRA_SECRET_SENTINEL_TOKEN_9918",
            },
            {
                "request_id": "Z",
                "event_type": "end",
                "timestamp_ms": 15,
                "status": "success",
            },
        ]
        sentinel_result = aggregate_traces(sentinel_events)
        self.assertNotIn("ULTRA_SECRET_SENTINEL_TOKEN_9918", repr(sentinel_result))
        for snap in sentinel_result.intermediate_states:
            self.assertFalse(hasattr(snap, "prompt"))
            for item in snap.summaries:
                self.assertFalse(hasattr(item, "prompt"))

    def test_step_by_step_invariants_and_immutability(self) -> None:
        result = aggregate_traces(FIXTURE_EVENTS)
        self.assertTrue(verify_state_invariants(result, len(FIXTURE_EVENTS)))
        self.assertEqual(len(result.intermediate_states), len(FIXTURE_EVENTS))

        expected_a_counts = [0, 1, 2, 2, 2, 2, 2, 2, 2]
        observed_a_counts = [
            snap.summary_map()["A"].tool_call_count
            for snap in result.intermediate_states
        ]
        self.assertEqual(observed_a_counts, expected_a_counts)

        # Final summaries derive identically from the last intermediate snapshot.
        self.assertEqual(
            dict(result.summaries),
            result.intermediate_states[-1].summary_map(),
        )

        # Snapshots, summaries, and result container are immutable.
        first_snap: TraceSnapshot = result.intermediate_states[0]
        first_summary: RequestSummary = result.summaries["A"]
        with self.assertRaises(FrozenInstanceError):
            first_snap.step = 99  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            first_summary.tool_call_count = 99  # type: ignore[misc]
        with self.assertRaises(TypeError):
            result.summaries["X"] = first_summary  # type: ignore[index]

    def test_boundary_empty_input(self) -> None:
        result = aggregate_traces([])
        self.assertEqual(result.intermediate_states, ())
        self.assertEqual(dict(result.summaries), {})
        self.assertTrue(verify_state_invariants(result, 0))

    def test_boundary_zero_ms_completed_trace(self) -> None:
        events = [
            {"request_id": "ZERO", "event_type": "start", "timestamp_ms": 500, "prompt": "hi"},
            {"request_id": "ZERO", "event_type": "end", "timestamp_ms": 500, "status": "success"},
        ]
        result = aggregate_traces(events)
        self.assertTrue(verify_state_invariants(result, 2))
        summary = result.summaries["ZERO"]
        self.assertEqual(summary.duration_ms, 0)
        self.assertIsNotNone(summary.duration_ms)
        self.assertEqual(summary.tool_call_count, 0)
        self.assertEqual(summary.status, "success")

    def test_error_missing_start(self) -> None:
        with self.assertRaises(ValueError):
            aggregate_traces(
                [{"request_id": "M1", "event_type": "tool_call", "timestamp_ms": 10}]
            )
        with self.assertRaises(ValueError):
            aggregate_traces(
                [
                    {
                        "request_id": "M2",
                        "event_type": "end",
                        "timestamp_ms": 20,
                        "status": "success",
                    }
                ]
            )

    def test_error_inverted_timestamps(self) -> None:
        with self.assertRaises(ValueError):
            aggregate_traces(
                [
                    {"request_id": "I1", "event_type": "start", "timestamp_ms": 100},
                    {
                        "request_id": "I1",
                        "event_type": "end",
                        "timestamp_ms": 99,
                        "status": "success",
                    },
                ]
            )
        with self.assertRaises(ValueError):
            aggregate_traces(
                [
                    {"request_id": "I2", "event_type": "start", "timestamp_ms": 100},
                    {"request_id": "I2", "event_type": "tool_call", "timestamp_ms": 95},
                ]
            )

    def test_error_invalid_events(self) -> None:
        bad_cases: list[list[object]] = [
            ["not-a-mapping"],
            [{"request_id": "", "event_type": "start", "timestamp_ms": 1}],
            [{"request_id": "X", "event_type": "unknown", "timestamp_ms": 1}],
            [{"request_id": "X", "event_type": "start", "timestamp_ms": -1}],
            [{"request_id": "X", "event_type": "start", "timestamp_ms": True}],
            [
                {"request_id": "X", "event_type": "start", "timestamp_ms": 10},
                {"request_id": "X", "event_type": "start", "timestamp_ms": 11},
            ],
            [
                {"request_id": "X", "event_type": "start", "timestamp_ms": 10},
                {"request_id": "X", "event_type": "end", "timestamp_ms": 12, "status": "ok"},
            ],
            [
                {"request_id": "X", "event_type": "start", "timestamp_ms": 10},
                {"request_id": "X", "event_type": "end", "timestamp_ms": 12, "status": "success"},
                {"request_id": "X", "event_type": "tool_call", "timestamp_ms": 13},
            ],
        ]
        for case in bad_cases:
            with self.subTest(case=case):
                with self.assertRaises(ValueError):
                    aggregate_traces(case)  # type: ignore[arg-type]

    def test_verify_state_invariants_rejects_broken_result(self) -> None:
        broken_summary = RequestSummary(
            request_id="C",
            start_ms=300,
            end_ms=None,
            duration_ms=0,
            tool_call_count=1,
            status="incomplete",
        )
        broken_snap = TraceSnapshot(
            step=1,
            event_request_id="C",
            event_type="start",
            timestamp_ms=300,
            summaries=(broken_summary,),
        )
        broken_result = AggregationResult(
            intermediate_states=(broken_snap,),
            summaries={"C": broken_summary},
        )
        with self.assertRaises(AssertionError):
            verify_state_invariants(broken_result, 1)

    def test_fresh_process_cli_execution(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Step Snapshots:", proc.stdout)
        self.assertIn("Step 9:", proc.stdout)
        self.assertIn("A: status=success, duration_ms=12, tool_call_count=2", proc.stdout)
        self.assertIn("B: status=failure, duration_ms=7, tool_call_count=1", proc.stdout)
        self.assertIn("C: status=incomplete, duration_ms=None, tool_call_count=1", proc.stdout)
        self.assertIn("Invariants: PASS", proc.stdout)
        self.assertNotIn("SENSITIVE_PROMPT_", proc.stdout)
        self.assertNotIn("SENSITIVE_PROMPT_", proc.stderr)


if __name__ == "__main__":
    unittest.main()

"""Executable verification check script for R17-T007."""

from __future__ import annotations

from pathlib import Path
import sys

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import WORKED_FIXTURE, plan_execution_order


def run_checks() -> None:
    """Verify worked fixture, cycle rejection, and unknown dependency reporting."""
    actual_order = plan_execution_order(WORKED_FIXTURE)
    assert actual_order == ["A", "B", "C"], (
        f"Expected ['A', 'B', 'C'] for WORKED_FIXTURE, got {actual_order}"
    )
    print(f"[PASS] Worked fixture {WORKED_FIXTURE} -> {actual_order}")

    try:
        plan_execution_order({"A": ["B"], "B": ["A"]})
    except ValueError as exc:
        assert "Cycle" in str(exc), f"Expected 'Cycle' in error message, got: {exc}"
        print(f"[PASS] Cycle rejection (A <-> B): {exc}")
    else:
        raise AssertionError("Expected ValueError for cycle {'A': ['B'], 'B': ['A']}")

    try:
        plan_execution_order({"A": [], "B": ["X"]})
    except ValueError as exc:
        msg = str(exc)
        assert "B" in msg and "X" in msg, (
            f"Expected 'B' and 'X' in unknown dependency error, got: {msg}"
        )
        print(f"[PASS] Unknown dependency rejection (B -> X): {msg}")
    else:
        raise AssertionError(
            "Expected ValueError for unknown dependency {'A': [], 'B': ['X']}"
        )

    print("[PASS] All R17-T007 applied checks succeeded.")


def main() -> None:
    try:
        run_checks()
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

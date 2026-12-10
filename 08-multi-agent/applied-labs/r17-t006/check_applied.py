"""Executable verification script for R17-T006 applied lab."""

from __future__ import annotations

import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    FIXTURE_PLAN,
    plan_execution_order,
    verify_baseline_equivalence,
)


def main() -> None:
    try:
        order = plan_execution_order(FIXTURE_PLAN)
        assert order == ["A", "B", "C"], f"Expected ['A', 'B', 'C'], got {order}"
        print(f"[PASS] Linear fixture order: {order}")

        try:
            plan_execution_order({"A": ["B"], "B": ["A"]})
            raise AssertionError("Expected ValueError for cycle A -> B -> A, none raised.")
        except ValueError as exc:
            assert "Cycle" in str(exc), f"Unexpected cycle error message: {exc}"
            print(f"[PASS] Cycle rejection (A -> B -> A): {exc}")

        try:
            plan_execution_order({"A": [], "B": ["X"]})
            raise AssertionError("Expected ValueError for unknown dep B -> X, none raised.")
        except ValueError as exc:
            msg = str(exc)
            assert "B" in msg and "X" in msg, f"Expected task 'B' and dep 'X' in {msg!r}"
            print(f"[PASS] Unknown dependency rejection (B -> X): {msg}")

        equivalent, eq_order = verify_baseline_equivalence(FIXTURE_PLAN)
        assert equivalent and eq_order == ["A", "B", "C"], (
            f"Baseline equivalence failed: equivalent={equivalent}, order={eq_order}"
        )
        print(f"[PASS] Baseline vs refactored equivalence on FIXTURE_PLAN: {eq_order}")
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

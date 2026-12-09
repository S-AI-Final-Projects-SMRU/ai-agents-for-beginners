"""Applied check script for R17-T008 (pre-execution allowlist & schema validation)."""

from __future__ import annotations

import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import StubExecutor, evaluate_and_execute  # noqa: E402


def main() -> None:
    executor = StubExecutor()

    # 1. Allowed read
    res1 = evaluate_and_execute({"tool": "read", "args": {"path": "docs/policy.md"}}, executor)
    assert res1["allowed"] is True and res1["executed"] is True, f"Expected allowed read, got {res1}"
    assert len(executor.calls) == 1, f"Expected 1 stub call, got {len(executor.calls)}"
    print("[PASS] Allowed 'read' executed and recorded 1 StubExecutor call.")

    # 2. Rejected unknown tool ('delete') with zero new executor calls
    res2 = evaluate_and_execute({"tool": "delete", "args": {"path": "docs/policy.md"}}, executor)
    assert res2["allowed"] is False and res2["executed"] is False, f"Expected rejected delete, got {res2}"
    assert res2["error_code"] == "UNKNOWN_TOOL", f"Expected UNKNOWN_TOOL, got {res2}"
    assert len(executor.calls) == 1, f"Expected stub calls unchanged at 1, got {len(executor.calls)}"
    print("[PASS] Unknown tool 'delete' rejected with UNKNOWN_TOOL and 0 new executor calls.")

    # 3. Rejected missing required arg ('read' with {}) with zero new executor calls
    res3 = evaluate_and_execute({"tool": "read", "args": {}}, executor)
    assert res3["allowed"] is False and res3["executed"] is False, f"Expected rejected empty args, got {res3}"
    assert res3["error_code"] == "MISSING_REQUIRED_ARG", f"Expected MISSING_REQUIRED_ARG, got {res3}"
    assert "path" in res3["reason"], f"Expected 'path' in error reason, got {res3}"
    assert len(executor.calls) == 1, f"Expected stub calls unchanged at 1, got {len(executor.calls)}"
    print("[PASS] Missing required arg rejected with MISSING_REQUIRED_ARG and 0 new executor calls.")

    # 4. Recovery on next valid input
    res4 = evaluate_and_execute({"tool": "read", "args": {"path": "docs/guide.md"}}, executor)
    assert res4["allowed"] is True and res4["executed"] is True, f"Expected recovery read, got {res4}"
    assert res4["result"]["path"] == "docs/guide.md", f"Expected docs/guide.md, got {res4}"
    assert len(executor.calls) == 2, f"Expected 2 total stub calls after recovery, got {len(executor.calls)}"
    print("[PASS] Recovered on next valid 'read' input; total StubExecutor calls = 2.")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)

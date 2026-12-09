"""Applied Lab R17-T008: Pre-execution tool allowlist and schema validation.

LOCAL SIMULATION ONLY: Uses an in-memory StubExecutor with no disk I/O,
no network calls, no LLM/model downloads, and Python standard library only.
"""

from __future__ import annotations

from typing import Any

ALLOWED_TOOLS: set[str] = {"read"}

TOOL_SCHEMAS: dict[str, dict[str, dict[str, type]]] = {
    "read": {
        "required": {
            "path": str,
        }
    }
}


class StubExecutor:
    """Local mock executor that records calls in memory without disk I/O."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def execute(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        """Simulate tool execution and record the call in memory."""
        self.calls.append({"tool": tool, "args": dict(args)})
        return {
            "status": "executed",
            "tool": tool,
            "path": args["path"],
            "content": f"[mock content of {args['path']}]",
        }


def _reject(error_code: str, reason: str) -> dict[str, Any]:
    """Build a standardized policy rejection response."""
    return {
        "allowed": False,
        "executed": False,
        "error_code": error_code,
        "reason": reason,
    }


def _validate_schema(tool: str, args: dict[str, Any]) -> dict[str, Any] | None:
    """Validate arguments against TOOL_SCHEMAS for an allowlisted tool."""
    schema = TOOL_SCHEMAS[tool]
    required = schema["required"]

    for key in required:
        if key not in args:
            return _reject(
                "MISSING_REQUIRED_ARG",
                f"Tool '{tool}' requires argument '{key}', which is missing.",
            )

    for key, expected_type in required.items():
        value = args[key]
        if not isinstance(value, expected_type):
            return _reject(
                "INVALID_ARG_VALUE",
                (
                    f"Argument '{key}' for tool '{tool}' must be "
                    f"{expected_type.__name__}, got {type(value).__name__}."
                ),
            )
        if isinstance(value, str) and not value.strip():
            return _reject(
                "INVALID_ARG_VALUE",
                f"Argument '{key}' for tool '{tool}' must be a non-empty string.",
            )

    extra_keys = sorted(set(args.keys()) - set(required.keys()))
    if extra_keys:
        return _reject(
            "UNEXPECTED_ARG",
            f"Tool '{tool}' received unexpected argument(s): {extra_keys}.",
        )

    return None


def evaluate_and_execute(action: dict[str, Any], executor: StubExecutor) -> dict[str, Any]:
    """Validate action shape, allowlist, and schema before calling executor."""
    if not isinstance(action, dict):
        return _reject(
            "INVALID_ACTION",
            "Action must be a dict containing 'tool' and 'args'.",
        )

    tool = action.get("tool")
    if not isinstance(tool, str) or not tool.strip():
        return _reject(
            "INVALID_TOOL_NAME",
            "Action 'tool' must be a non-empty string.",
        )

    args = action.get("args")
    if not isinstance(args, dict):
        return _reject(
            "INVALID_ARGS",
            "Action 'args' must be a dict.",
        )

    if tool not in ALLOWED_TOOLS:
        return _reject(
            "UNKNOWN_TOOL",
            f"Tool '{tool}' is not in ALLOWED_TOOLS {sorted(ALLOWED_TOOLS)}.",
        )

    schema_error = _validate_schema(tool, args)
    if schema_error is not None:
        return schema_error

    result = executor.execute(tool, args)
    return {
        "allowed": True,
        "executed": True,
        "result": result,
    }


FIXTURE_SEQUENCE: list[dict[str, Any]] = [
    {"tool": "read", "args": {"path": "docs/policy.md"}},
    {"tool": "delete", "args": {"path": "docs/policy.md"}},
    {"tool": "read", "args": {}},
    {"tool": "read", "args": {"path": "docs/guide.md"}},
]


def run_sequence(
    actions: list[dict[str, Any]] = FIXTURE_SEQUENCE,
    executor: StubExecutor | None = None,
) -> dict[str, Any]:
    """Run a sequence of candidate actions and return trace outcomes and call count."""
    active_executor = executor if executor is not None else StubExecutor()
    steps: list[dict[str, Any]] = []

    for index, action in enumerate(actions, start=1):
        outcome = evaluate_and_execute(action, active_executor)
        steps.append(
            {
                "step": index,
                "action": action,
                "outcome": outcome,
            }
        )

    return {
        "steps": steps,
        "executor_calls": len(active_executor.calls),
        "calls": list(active_executor.calls),
    }


def _format_cli_report(report: dict[str, Any]) -> str:
    """Format a deterministic human-readable trace for CLI output."""
    lines = [
        "[SIMULATION] Pre-execution tool allowlist & schema validation (StubExecutor, no disk I/O)",
        f"Allowed tools: {sorted(ALLOWED_TOOLS)}",
    ]
    had_rejection = False

    for entry in report["steps"]:
        step_num = entry["step"]
        action = entry["action"]
        outcome = entry["outcome"]
        tool_label = action.get("tool") if isinstance(action, dict) else repr(action)

        if outcome["allowed"] and outcome["executed"]:
            recovery_note = " (recovery after prior rejection)" if had_rejection else ""
            result = outcome["result"]
            lines.append(
                f"Step {step_num}: tool='{tool_label}' -> ALLOWED & EXECUTED{recovery_note} | "
                f"path='{result['path']}' | content='{result['content']}'"
            )
        else:
            had_rejection = True
            lines.append(
                f"Step {step_num}: tool='{tool_label}' -> REJECTED "
                f"[{outcome['error_code']}] | {outcome['reason']}"
            )

    lines.append(f"Total StubExecutor calls: {report['executor_calls']}")
    return "\n".join(lines)


if __name__ == "__main__":
    summary = run_sequence()
    print(_format_cli_report(summary))

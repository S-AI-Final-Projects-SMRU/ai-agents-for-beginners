# Applied Lab R17-T008: Pre-Execution Tool Allowlist & Schema Validation

> **Simulation Notice:** This lab is a **local deterministic simulation/mock** built solely with the Python standard library. It uses an in-memory `StubExecutor` and performs **no** disk I/O, network requests, model downloads, or cloud/Foundry API calls.

## How This Illustrates Lesson 06

In [`06-building-trustworthy-agents/README.md`](../../README.md), trustworthy agents defend against prompt manipulation, unauthorized access to critical systems, and cascading errors by enforcing explicit validation checks and least-privilege access before actions execute.

[`example.py`](./example.py) demonstrates a deterministic pre-execution gate (`evaluate_and_execute`) with:

1. **Strict validation order before execution:**
   1. Verify the action payload is a `dict` with a non-empty string `"tool"` and a `dict` `"args"`.
   2. Enforce a least-privilege allowlist (`ALLOWED_TOOLS = {"read"}`), rejecting any other tool (e.g., `"delete"`) with `UNKNOWN_TOOL`.
   3. Validate arguments against `TOOL_SCHEMAS`: reject missing required keys (`MISSING_REQUIRED_ARG`), invalid types or blank strings (`INVALID_ARG_VALUE`), and unexpected extra keys (`UNEXPECTED_ARG`).
   4. Invoke `StubExecutor.execute(tool, args)` **only** after all checks pass.
2. **Refusal trace & zero side effects on rejection:** Rejected calls never reach `StubExecutor`, leaving `executor.calls` unchanged.

## Where These Simplifications Stop

This lab intentionally isolates pre-execution policy mechanics and does **not** implement production security controls:

- **Static allowlist & flat schema:** Real agents require per-user/per-role authorization, dynamic policy evaluation, and nested schema validation.
- **No filesystem or path-traversal sandboxing:** `StubExecutor` only formats a mock string (`[mock content of <path>]`). A real file reader must canonicalize paths, enforce root jail boundaries, and prevent `..` or symlink traversal.
- **No authentication, rate limiting, or LLM integration:** There are no Entra ID tokens, human-in-the-loop prompts, or model calls.

## Missing-Data Error & Recovery Case

`FIXTURE_SEQUENCE` exercises a normal call, an allowlist violation, a missing-data failure, and clean recovery:

1. `{"tool": "read", "args": {"path": "docs/policy.md"}}` -> **Allowed & executed** (`StubExecutor` call #1)
2. `{"tool": "delete", "args": {"path": "docs/policy.md"}}` -> **Rejected (`UNKNOWN_TOOL`)**: `"delete"` is not in `["read"]`; `StubExecutor` is not called.
3. `{"tool": "read", "args": {}}` -> **Rejected (`MISSING_REQUIRED_ARG`)**: `Tool 'read' requires argument 'path', which is missing.`; `StubExecutor` is not called.
4. `{"tool": "read", "args": {"path": "docs/guide.md"}}` -> **Allowed & executed (recovery)** (`StubExecutor` call #2).

Total `StubExecutor` calls after all 4 steps: `2`.

## Exact Invocation Commands & Expected Output

Run from the repository root:

```bash
python3 06-building-trustworthy-agents/applied-labs/r17-t008/example.py
```

Expected output:

```text
[SIMULATION] Pre-execution tool allowlist & schema validation (StubExecutor, no disk I/O)
Allowed tools: ['read']
Step 1: tool='read' -> ALLOWED & EXECUTED | path='docs/policy.md' | content='[mock content of docs/policy.md]'
Step 2: tool='delete' -> REJECTED [UNKNOWN_TOOL] | Tool 'delete' is not in ALLOWED_TOOLS ['read'].
Step 3: tool='read' -> REJECTED [MISSING_REQUIRED_ARG] | Tool 'read' requires argument 'path', which is missing.
Step 4: tool='read' -> ALLOWED & EXECUTED (recovery after prior rejection) | path='docs/guide.md' | content='[mock content of docs/guide.md]'
Total StubExecutor calls: 2
```

Run the unit tests and applied check script:

```bash
python3 -m unittest discover -s 06-building-trustworthy-agents/applied-labs/r17-t008 -p "test_*.py" -v
python3 06-building-trustworthy-agents/applied-labs/r17-t008/check_applied.py
```

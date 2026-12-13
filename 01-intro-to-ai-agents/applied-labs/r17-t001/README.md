# Applied Lab R17-T001: Scripted Agent Step Budget, Termination & Traceability

> **Simulation / Mock Notice:** This lab is a **local deterministic simulation/mock** built with the Python standard library only. It replays a scripted `plan` against fixed in-memory `MOCK_TOOL_OUTPUTS`. No Large Language Model (LLM), cloud service, external API, network call, or GPU hardware is used, and no claims are made about real hardware, cloud deployments, or trained-model performance.

## Connection to Lesson 01 (`01-intro-to-ai-agents/README.md`)

In [Lesson 01](../../README.md), an AI Agent is described as a system that takes multi-step actions using tools within an environment rather than producing a single text completion, and requires observability so developers can see what the agent did and debug failures. This minimal lab isolates three foundational loop-control properties using deterministic fixtures:

1. **Step Budget (`max_steps = 3`):** Prevents runaway or infinite action loops by capping execution at a hard step limit (`budget_exceeded`).
2. **Explicit Termination (`"stop"`):** Halts execution immediately when a stop action is reached (`stopped`) and guarantees no subsequent mock tools are invoked.
3. **Traceability (`tool_calls`, `trace`):** Records every executed mock tool call and step-level `(step, action, outcome)` tuple in order for post-run inspection.

### Where These Simplifications Stop

- **No LLM reasoning:** `plan` is a hardcoded or caller-supplied iterable of action strings rather than model-generated tool choices.
- **Static mock tool outputs:** `"inspect"` and `"answer"` read from `MOCK_TOOL_OUTPUTS` in memory instead of querying real sensors, databases, or external APIs.
- **No dynamic replanning or memory:** Step outcomes do not alter future planned actions, and there is no short-term conversation state or long-term memory store.

## Public Input/Output to Lesson Concept Mapping

| Symbol / Field | Role in `example.py` | Lesson 01 Agent Concept |
|---|---|---|
| `plan: Iterable[str]` | Ordered stream or sequence of scripted actions (`"inspect"`, `"answer"`, `"stop"`) | Simulated action sequence (replacing LLM planning) |
| `max_steps: int` (default `MAX_STEPS = 3`) | Hard upper bound on executed steps; must be `>= 1` | **Step budget** preventing unbounded multi-step loops |
| `status: str` | `"stopped"`, `"budget_exceeded"`, or `"plan_exhausted"` | **Termination** reason explaining why the agent loop halted |
| `steps_taken: int` | Total steps processed (`0` to `max_steps`) | **Step budget** consumption counter |
| `tool_calls: tuple[str, ...]` | Ordered tuple of mock tool names executed (excludes `"stop"`) | **Bounded tool execution** (verifies no tools run after `"stop"` or past `max_steps`) |
| `trace: tuple[TraceStep, ...]` | Immutable sequence of `TraceStep(step, action, outcome)` records | **Traceability** / observability log of every step and outcome |

## Files

- `example.py` — Minimal stdlib-only simulation (`TraceStep`, `AgentRunResult`, `run_scripted_agent`) and CLI runner.
- `test_example.py` — `unittest` suite covering normal termination, endless budget cap, post-stop guard, boundary/error inputs, and fresh-process CLI execution.
- `check_applied.py` — Standalone verification script printing `[PASS]` lines (exits non-zero on assertion failure).
- `README.md` — This documentation.

## Invocation Commands & Expected Outputs

Run all commands from the repository root:

### 1. Run the CLI simulation (`example.py`)

```bash
python3 01-intro-to-ai-agents/applied-labs/r17-t001/example.py
```

Expected stdout (exit code `0`):

```text
R17-T001 Local Deterministic Simulation/Mock (stdlib only; no LLM, cloud API, or GPU)
[normal] status='stopped' steps_taken=3 tool_calls=('inspect', 'answer') trace=[(1: inspect -> 'observed local fixture'), (2: answer -> 'generated local answer'), (3: stop -> 'terminated')]
[endless_budget] status='budget_exceeded' steps_taken=3 tool_calls=('inspect', 'inspect', 'inspect') trace=[(1: inspect -> 'observed local fixture'), (2: inspect -> 'observed local fixture'), (3: inspect -> 'observed local fixture')]
[post_stop_guard] status='stopped' steps_taken=2 tool_calls=('inspect',) trace=[(1: inspect -> 'observed local fixture'), (2: stop -> 'terminated')]
```

### 2. Run the unit test suite (`test_example.py`)

```bash
python3 -m unittest discover -s 01-intro-to-ai-agents/applied-labs/r17-t001 -p "test_*.py" -v
```

Expected: 9 tests pass (`OK`), exit code `0`.

### 3. Run the applied check script (`check_applied.py`)

```bash
python3 01-intro-to-ai-agents/applied-labs/r17-t001/check_applied.py
```

Expected stdout (exit code `0`):

```text
[PASS] normal termination: stopped in 3 steps with 2 mock tool calls
[PASS] endless plan cap: halted at 3 steps with budget_exceeded
[PASS] post-stop guard: zero mock tool calls executed after 'stop'
```

## Fixtures Summary (`MAX_STEPS = 3`)

- **Normal plan** (`["inspect", "answer", "stop"]`): `status='stopped'`, `steps_taken=3`, `tool_calls=('inspect', 'answer')`
- **Endless plan** (`itertools.repeat("inspect")`): `status='budget_exceeded'`, `steps_taken=3`, `tool_calls=('inspect', 'inspect', 'inspect')`
- **Post-stop guard** (`["inspect", "stop", "answer"]`): `status='stopped'`, `steps_taken=2`, `tool_calls=('inspect',)` (`"answer"` is never called)

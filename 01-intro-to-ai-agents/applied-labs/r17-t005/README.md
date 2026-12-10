# Applied Lab R17-T005: Bounded Scripted Agent & Callable Local Adapter

> **Simulation / Mock Notice:** This lab is a **local deterministic simulation/mock** implemented solely with the Python standard library. It uses a scripted action plan and an in-memory local callable adapter—there is **no LLM, no cloud API, no network I/O, and no GPU**. Nothing here measures or claims real hardware, cloud service, or trained-model performance.

---

## Lesson Mapping & Where Simplifications Stop

In [Lesson 01: Introduction to AI Agents](../../README.md), an agent operates inside an environment using sensors and actuators across multiple steps rather than answering in a single prompt. To stay safe and observable, a real agent loop needs three structural properties:

1. **Step Budget (`MAX_STEPS = 3`)** — Bounds how many loop iterations an agent can take so an uncooperative or looping plan cannot run forever.
2. **Explicit Termination (`"stop"`)** — Stops the loop immediately when the terminal action is encountered, guaranteeing no downstream tool calls execute afterward.
3. **Action Traceability (`TraceEntry`, `AgentRunResult`)** — Captures an immutable, ordered record `(step, action, output)` alongside final run status (`"stopped"`, `"budget_exceeded"`, or `"plan_exhausted"`) and recorded tool calls.

### Where These Simplifications Stop

- Real agents rely on an LLM or planner to choose actions dynamically from observations; this lab substitutes a fixed, scripted `Iterable[str]` plan.
- Real agents pass structured arguments to tools and recover from tool errors; this lab passes bare action strings (`"inspect"`, `"answer"`, `"stop"`) and raises immediately on unknown actions.

---

## Callable Interface & Local Adapter

All tool dependencies in [`example.py`](./example.py) sit behind a single callable boundary:

```python
ToolAdapter = Callable[[str], str]
```

`run_scripted_agent(plan, tool_adapter, max_steps=MAX_STEPS)` depends only on `ToolAdapter` being callable—not on any concrete class, SDK, or transport. By default, the lab supplies `DeterministicLocalAdapter`, which records every action in `self.calls` and returns fixed strings for `"inspect"` and `"answer"`, raising `ValueError` for unknown actions. Any custom callable `lambda action: f"custom:{action}"` can be swapped in without modifying `run_scripted_agent`.

### What This Mock Does NOT Establish

Because `DeterministicLocalAdapter` is an in-memory lookup table, passing these checks **does NOT establish** any of the following real-service behaviors:

- **Network latency, retries, or timeouts** when calling remote APIs or tool servers.
- **Rate limits, quota exhaustion, or authentication/authorization failures** (e.g., Entra ID / API key errors).
- **External side effects or persistence** (e.g., database mutations, bookings, or transactional rollbacks).
- **Non-deterministic LLM planning or tool-argument generation** (hallucinated tool names, malformed JSON arguments, or prompt-injection behavior).

---

## Exact Fixtures, Commands, and Expected Outputs

Run all commands from the repository root (`ai-agents-for-beginners/`):

### 1. Run the CLI Simulation

```bash
python3 01-intro-to-ai-agents/applied-labs/r17-t005/example.py
```

Fixtures exercised and expected outputs:

| Case | Input Plan Fixture | Expected `status` | Expected `steps_taken` | Expected `adapter.calls` |
|---|---|---|---|---|
| Normal | `("inspect", "answer", "stop")` | `'stopped'` | `3` | `['inspect', 'answer']` |
| Endless budget | `itertools.repeat("inspect")` | `'budget_exceeded'` | `3` | `['inspect', 'inspect', 'inspect']` |
| Post-stop guard | `["inspect", "stop", "answer"]` | `'stopped'` | `2` | `['inspect']` |

Exact stdout lines:

```text
R17-T005 Deterministic Local Simulation (no LLM, no network, stdlib only)
[normal] status='stopped' steps_taken=3 adapter.calls=['inspect', 'answer'] trace=[(1: inspect -> 'observed: local fixture state'), (2: answer -> 'drafted: deterministic local answer'), (3: stop -> 'terminated')]
[endless_budget] status='budget_exceeded' steps_taken=3 adapter.calls=['inspect', 'inspect', 'inspect'] trace=[(1: inspect -> 'observed: local fixture state'), (2: inspect -> 'observed: local fixture state'), (3: inspect -> 'observed: local fixture state')]
[post_stop_guard] status='stopped' steps_taken=2 adapter.calls=['inspect'] trace=[(1: inspect -> 'observed: local fixture state'), (2: stop -> 'terminated')]
```

### 2. Run the Unit Test Suite

```bash
python3 -m unittest discover -s 01-intro-to-ai-agents/applied-labs/r17-t005 -p "test_*.py" -v
```

Expected: all 7 tests in [`test_example.py`](./test_example.py) pass with exit code `0`.

### 3. Run the Applied Verification Script

```bash
python3 01-intro-to-ai-agents/applied-labs/r17-t005/check_applied.py
```

Expected stdout (exit code `0`):

```text
[PASS] normal termination: [inspect, answer, stop] -> stopped in 3 steps
[PASS] endless plan cap: stopped at 3 steps with status='budget_exceeded'
[PASS] post-stop guard: zero tool calls executed after 'stop'
[PASS] callable interface swap: custom local adapter executed identically
```

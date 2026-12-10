# Applied Lab R17-T006: Multi-Agent Task Dependency Validator

> **Simulation / Mock Notice:** This lab is a **local deterministic simulation/mock** built strictly with the Python standard library (`heapq`, `collections.abc`). It does **not** invoke any LLM, multi-agent framework runtime, cloud service, GPU, or external tool execution, and makes no claims about real hardware, cloud services, or trained-model performance.

## Connection to Lesson 08 (`08-multi-agent/README.md`)

Lesson 08 introduces how specialized agents coordinate actions, hand off tasks, and maintain visibility into multi-agent interactions. In a multi-agent workflow, tasks assigned to specialized agents often depend on upstream outputs from other tasks:

- **Dependency graph:** Each task ID maps to the upstream task IDs it must wait for before starting.
- **Execution order:** Kahn's topological sort with deterministic ascending `task_id` tie-breaking (`heapq`) computes a reproducible execution sequence.
- **Cycle and reference handling:** Circular handoffs (`A -> B -> A`) and references to non-existent tasks (`B -> X`) are caught upfront before any simulated agent executes.

### Where These Simplifications Stop

This lab models only static pre-execution planning:
- The dependency graph is fixed upfront rather than dynamically spawned at runtime by an orchestrator or LLM.
- Tasks are ordered into a single sequential list (`list[str]`) rather than dispatched to parallel worker pools or asynchronous message queues.
- No inter-agent message payloads, retries, tool calls, or human-in-the-loop approvals are executed.

## Baseline vs. Refactored Responsibility

1. **Baseline (`plan_execution_order_baseline`):** A single monolithic function that validates input structure, verifies all dependency references, runs Kahn's topological sort, and detects cycles.
2. **Extracted responsibility (`validate_task_dependencies`):** Extracted into its own function that validates non-empty mappings, non-blank string IDs, and known dependency references, returning a deduplicated `dict[str, list[str]]` copy.
3. **Refactored planner (`plan_execution_order`):** Calls `validate_task_dependencies(tasks)` first, then performs Kahn's topological sort and cycle rejection.
4. **Equivalence proof (`verify_baseline_equivalence`):** Verifies that `plan_execution_order_baseline(tasks) == plan_execution_order(tasks)` on `FIXTURE_PLAN` (`{"A": [], "B": ["A"], "C": ["B"]}` -> `['A', 'B', 'C']`) and matching error messages on cycle/unknown-dependency fixtures.

## Fixture & Commands

**Fixture (`FIXTURE_PLAN`):**

```python
{"A": [], "B": ["A"], "C": ["B"]}
```

**Run from repository root:**

```bash
python3 08-multi-agent/applied-labs/r17-t006/example.py
python3 -m unittest discover -s 08-multi-agent/applied-labs/r17-t006 -p "test_*.py" -v
python3 08-multi-agent/applied-labs/r17-t006/check_applied.py
```

**Expected output from `example.py`:**

```text
Simulation notice: local stdlib-only deterministic DAG planner (no LLM/API).
Fixture plan: {'A': [], 'B': ['A'], 'C': ['B']}
Baseline order: ['A', 'B', 'C']
Refactored order: ['A', 'B', 'C']
Equivalence check: equivalent=True, order=['A', 'B', 'C']
Sample cycle rejection (A <-> B): ValueError: Cycle detected involving tasks: ['A', 'B']
Sample unknown-dependency rejection (B -> X): ValueError: Task 'B' depends on unknown task 'X'.
```

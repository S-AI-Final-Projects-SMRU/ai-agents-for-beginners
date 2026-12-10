# Applied Lab R17-T007: Task-Plan Topological Validator

> **Simulation / Mock Notice:** This lab is a **local deterministic simulation/mock** built strictly with the Python standard library (`collections.abc`, `heapq`). It performs in-memory directed acyclic graph (DAG) validation and topological ordering only. It does **not** invoke an LLM planner, execute real tools, download models, or call cloud services/GPUs.

## Concept Connection (`07-planning-design/README.md`)

In [Lesson 7: Planning Design](../../README.md), a planner decomposes an overall goal into structured subtasks and organizes them into a logical execution sequence. When subtasks depend on outputs from earlier subtasks, the plan forms a dependency graph that must be validated before execution:

- **Dependency Graph:** Each task declares prerequisite task IDs (`task_id -> [prerequisites]`), and every referenced prerequisite must exist in the plan.
- **Execution Order:** Valid DAGs are ordered topologically using Kahn's algorithm with a min-heap (`heapq`) so independent ready tasks run in deterministic ascending `task_id` order.
- **Cycle Handling:** Mutual or self-referential dependencies are detected when nodes remain with non-zero in-degree after Kahn's traversal and rejected with a clear `ValueError`.

## Where Simplifications Stop

This lab intentionally isolates deterministic plan validation and does **not** model:

- Dynamic iterative re-planning when intermediate subtask outputs change the goal.
- Parallel worker pool scheduling, resource quotas, or runtime timeouts.
- Subtask execution, retry/backoff policies, or LLM-based plan synthesis.

## Worked Input-to-Output Explanation

### 1. Worked Passing Trace (`WORKED_FIXTURE`)

Input mapping (`{"A": [], "B": ["A"], "C": ["B"]}`):

1. **Input & Dependency Validation:** All keys (`"A"`, `"B"`, `"C"`) are non-empty strings, and every declared prerequisite (`"A"` for `"B"`, `"B"` for `"C"`) exists in `tasks`.
2. **Initial In-Degrees & Adjacency List:**
   - `in_degree = {"A": 0, "B": 1, "C": 1}`
   - `dependents = {"A": ["B"], "B": ["C"], "C": []}`
   - Initial min-heap `ready = ["A"]`
3. **Kahn's Topological Sort Transitions:**
   - Pop `"A"` -> `order = ["A"]`. Decrement `"B"` in-degree (`1 -> 0`) -> push `"B"` (`ready = ["B"]`).
   - Pop `"B"` -> `order = ["A", "B"]`. Decrement `"C"` in-degree (`1 -> 0`) -> push `"C"` (`ready = ["C"]`).
   - Pop `"C"` -> `order = ["A", "B", "C"]`. No dependents remain (`ready = []`).
4. **Final Output:** `len(order) == 3 == len(tasks)` -> returns `['A', 'B', 'C']`.

Verified by regression test `test_worked_example_regression` in [`test_example.py`](./test_example.py) and [`check_applied.py`](./check_applied.py).

### 2. Worked Failure Traces

- **Cycle Rejection (`{"A": ["B"], "B": ["A"]}`):**
  - `in_degree = {"A": 1, "B": 1}`, `ready = []`.
  - Kahn's loop processes `0` nodes (`len(order) == 0 != 2`).
  - Remaining nodes with `in_degree > 0` are `['A', 'B']`.
  - Raises `ValueError: Cycle detected involving tasks: ['A', 'B']`.
  - Verified by `test_two_node_cycle_rejected` in [`test_example.py`](./test_example.py) and [`check_applied.py`](./check_applied.py).
- **Unknown Dependency Rejection (`{"A": [], "B": ["X"]}`):**
  - Pre-sort validation checks every prerequisite against `tasks.keys()`.
  - `"X"` is absent from `{"A", "B"}`.
  - Raises `ValueError: Task 'B' depends on unknown task 'X'.`.
  - Verified by `test_unknown_dependency_rejected` in [`test_example.py`](./test_example.py) and [`check_applied.py`](./check_applied.py).

## Exact Invocation Commands & Expected Output

Run from the repository root:

```bash
python3 07-planning-design/applied-labs/r17-t007/example.py
```

Expected output:

```text
[Simulation/Mock] Deterministic task-plan topological validator (Python stdlib only; no LLM or external services).
Worked fixture input: {'A': [], 'B': ['A'], 'C': ['B']}
Validated execution order: ['A', 'B', 'C']
Cycle rejection ({'A': ['B'], 'B': ['A']}): Cycle detected involving tasks: ['A', 'B']
Unknown dependency rejection ({'A': [], 'B': ['X']}): Task 'B' depends on unknown task 'X'.
```

Run the unit test suite and applied check script:

```bash
python3 -m unittest discover -s 07-planning-design/applied-labs/r17-t007 -p "test_*.py" -v
python3 07-planning-design/applied-labs/r17-t007/check_applied.py
```

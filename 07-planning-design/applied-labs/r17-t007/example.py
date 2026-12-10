"""Local deterministic task-plan topological validator (simulation/mock).

Uses the Python standard library only (`collections.abc`, `heapq`) to validate
a static task dependency graph and compute a deterministic execution order.
No LLM planner, cloud service, GPU, or external package is used.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import heapq

WORKED_FIXTURE: dict[str, list[str]] = {"A": [], "B": ["A"], "C": ["B"]}


def plan_execution_order(tasks: Mapping[str, Sequence[str]]) -> list[str]:
    """Return a deterministic topological execution order for ``tasks``.

    Each entry maps ``task_id -> prerequisite task IDs`` that must complete
    before ``task_id`` can start. Uses Kahn's algorithm with a min-heap
    (``heapq``) so independent ready tasks execute in ascending ``task_id``
    order.

    Raises:
        ValueError: If ``tasks`` is empty, contains blank/non-string task IDs,
            references an unknown dependency, or contains a dependency cycle.
    """
    if not isinstance(tasks, Mapping) or not tasks:
        raise ValueError("Task mapping must be a non-empty mapping.")

    for task_id in tasks:
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError(f"Task ID must be a non-empty string, got {task_id!r}.")

    normalized_deps: dict[str, list[str]] = {}
    for task_id, deps in tasks.items():
        if isinstance(deps, (str, bytes)) or not isinstance(deps, Sequence):
            raise ValueError(
                f"Dependencies for task '{task_id}' must be a sequence of task IDs."
            )
        deduped: list[str] = []
        seen: set[str] = set()
        for dep in deps:
            if not isinstance(dep, str) or not dep.strip():
                raise ValueError(
                    f"Task '{task_id}' depends on invalid task ID {dep!r}."
                )
            if dep not in tasks:
                raise ValueError(
                    f"Task '{task_id}' depends on unknown task '{dep}'."
                )
            if dep not in seen:
                seen.add(dep)
                deduped.append(dep)
        normalized_deps[task_id] = deduped

    in_degree: dict[str, int] = {task_id: 0 for task_id in tasks}
    dependents: dict[str, list[str]] = {task_id: [] for task_id in tasks}

    for task_id, deps in normalized_deps.items():
        in_degree[task_id] = len(deps)
        for dep in deps:
            dependents[dep].append(task_id)

    ready: list[str] = [task_id for task_id, deg in in_degree.items() if deg == 0]
    heapq.heapify(ready)

    order: list[str] = []
    while ready:
        current = heapq.heappop(ready)
        order.append(current)
        for dependent in dependents[current]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                heapq.heappush(ready, dependent)

    if len(order) != len(tasks):
        blocked = sorted(task_id for task_id, deg in in_degree.items() if deg > 0)
        raise ValueError(f"Cycle detected involving tasks: {blocked}")

    return order


def main() -> None:
    """Run worked demonstration and failure cases for the local DAG validator."""
    print(
        "[Simulation/Mock] Deterministic task-plan topological validator "
        "(Python stdlib only; no LLM or external services)."
    )
    print(f"Worked fixture input: {WORKED_FIXTURE}")
    order = plan_execution_order(WORKED_FIXTURE)
    print(f"Validated execution order: {order}")

    cycle_fixture: dict[str, list[str]] = {"A": ["B"], "B": ["A"]}
    try:
        plan_execution_order(cycle_fixture)
    except ValueError as exc:
        print(f"Cycle rejection ({cycle_fixture}): {exc}")

    unknown_fixture: dict[str, list[str]] = {"A": [], "B": ["X"]}
    try:
        plan_execution_order(unknown_fixture)
    except ValueError as exc:
        print(f"Unknown dependency rejection ({unknown_fixture}): {exc}")


if __name__ == "__main__":
    main()

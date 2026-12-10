"""Local deterministic simulation of multi-agent task dependency planning.

This module uses only the Python standard library to validate task dependency
graphs and compute deterministic execution orders. It demonstrates the
dependency-graph and cycle-handling ideas from Lesson 08 without invoking any
LLM, network service, or external runtime.
"""

from __future__ import annotations

import heapq
from collections.abc import Mapping, Sequence

FIXTURE_PLAN: dict[str, list[str]] = {"A": [], "B": ["A"], "C": ["B"]}


def plan_execution_order_baseline(tasks: Mapping[str, Sequence[str]]) -> list[str]:
    """Monolithic baseline planner: validate dependencies and run Kahn's sort.

    Kept intact to verify behavioral equivalence after extracting
    ``validate_task_dependencies``.
    """
    if not isinstance(tasks, Mapping) or not tasks:
        raise ValueError("Task graph must be a non-empty mapping.")

    normalized: dict[str, list[str]] = {}
    for task_id, deps in tasks.items():
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError(f"Task ID must be a non-blank string, got {task_id!r}.")
        if isinstance(deps, (str, bytes)) or not isinstance(deps, Sequence):
            raise ValueError(
                f"Dependencies for task '{task_id}' must be a sequence of strings."
            )
        deduped: list[str] = []
        seen: set[str] = set()
        for dep in deps:
            if not isinstance(dep, str) or not dep.strip():
                raise ValueError(
                    f"Task '{task_id}' has invalid dependency ID {dep!r}."
                )
            if dep not in seen:
                seen.add(dep)
                deduped.append(dep)
        normalized[task_id] = deduped

    for task_id, deps in normalized.items():
        for dep in deps:
            if dep not in normalized:
                raise ValueError(
                    f"Task '{task_id}' depends on unknown task '{dep}'."
                )

    in_degree: dict[str, int] = {task_id: len(deps) for task_id, deps in normalized.items()}
    dependents: dict[str, list[str]] = {task_id: [] for task_id in normalized}
    for task_id, deps in normalized.items():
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

    if len(order) != len(normalized):
        blocked = sorted(task_id for task_id in normalized if task_id not in order)
        raise ValueError(f"Cycle detected involving tasks: {blocked}")

    return order


def validate_task_dependencies(tasks: Mapping[str, Sequence[str]]) -> dict[str, list[str]]:
    """Validate task IDs and dependency references, returning a normalized copy.

    Extracted responsibility from ``plan_execution_order_baseline``:
    - Ensures ``tasks`` is a non-empty mapping of non-blank string task IDs.
    - Ensures every dependency sequence contains non-blank string IDs.
    - Verifies every referenced dependency exists in ``tasks``.
    """
    if not isinstance(tasks, Mapping) or not tasks:
        raise ValueError("Task graph must be a non-empty mapping.")

    normalized: dict[str, list[str]] = {}
    for task_id, deps in tasks.items():
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError(f"Task ID must be a non-blank string, got {task_id!r}.")
        if isinstance(deps, (str, bytes)) or not isinstance(deps, Sequence):
            raise ValueError(
                f"Dependencies for task '{task_id}' must be a sequence of strings."
            )
        deduped: list[str] = []
        seen: set[str] = set()
        for dep in deps:
            if not isinstance(dep, str) or not dep.strip():
                raise ValueError(
                    f"Task '{task_id}' has invalid dependency ID {dep!r}."
                )
            if dep not in seen:
                seen.add(dep)
                deduped.append(dep)
        normalized[task_id] = deduped

    for task_id, deps in normalized.items():
        for dep in deps:
            if dep not in normalized:
                raise ValueError(
                    f"Task '{task_id}' depends on unknown task '{dep}'."
                )

    return normalized


def plan_execution_order(tasks: Mapping[str, Sequence[str]]) -> list[str]:
    """Validate dependencies via ``validate_task_dependencies`` and run Kahn's sort."""
    normalized = validate_task_dependencies(tasks)

    in_degree: dict[str, int] = {task_id: len(deps) for task_id, deps in normalized.items()}
    dependents: dict[str, list[str]] = {task_id: [] for task_id in normalized}
    for task_id, deps in normalized.items():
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

    if len(order) != len(normalized):
        blocked = sorted(task_id for task_id in normalized if task_id not in order)
        raise ValueError(f"Cycle detected involving tasks: {blocked}")

    return order


def verify_baseline_equivalence(
    tasks: Mapping[str, Sequence[str]],
) -> tuple[bool, list[str]]:
    """Confirm baseline and refactored planners produce identical execution orders."""
    baseline_order = plan_execution_order_baseline(tasks)
    refactored_order = plan_execution_order(tasks)
    if baseline_order != refactored_order:
        raise ValueError(
            f"Equivalence check failed: baseline={baseline_order} != refactored={refactored_order}"
        )
    return True, refactored_order


def main() -> None:
    """Run deterministic fixture demonstrations for CLI inspection."""
    print("Simulation notice: local stdlib-only deterministic DAG planner (no LLM/API).")
    print(f"Fixture plan: {FIXTURE_PLAN}")

    baseline_order = plan_execution_order_baseline(FIXTURE_PLAN)
    refactored_order = plan_execution_order(FIXTURE_PLAN)
    equivalent, verified_order = verify_baseline_equivalence(FIXTURE_PLAN)

    print(f"Baseline order: {baseline_order}")
    print(f"Refactored order: {refactored_order}")
    print(f"Equivalence check: equivalent={equivalent}, order={verified_order}")

    cycle_fixture = {"A": ["B"], "B": ["A"]}
    try:
        plan_execution_order(cycle_fixture)
    except ValueError as exc:
        print(f"Sample cycle rejection (A <-> B): ValueError: {exc}")

    unknown_dep_fixture = {"A": [], "B": ["X"]}
    try:
        plan_execution_order(unknown_dep_fixture)
    except ValueError as exc:
        print(f"Sample unknown-dependency rejection (B -> X): ValueError: {exc}")


if __name__ == "__main__":
    main()

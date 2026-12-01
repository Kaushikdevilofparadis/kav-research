"""Task graphs: YAML files describing research tasks, their agents and dependencies."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .registry import VALID_GATES, VALID_TIERS, Registry

TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


@dataclass(frozen=True)
class Task:
    id: str
    agent: str
    title: str
    instructions: str
    depends_on: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()          # repo-relative files given to the agent as context
    approval_gate: str | None = None      # if set, task waits for `kav approve` before running
    tier: str | None = None               # overrides the agent's default tier
    max_output_tokens: int | None = None


@dataclass(frozen=True)
class TaskGraph:
    name: str
    description: str
    tasks: dict[str, Task] = field(default_factory=dict)

    def topological_order(self) -> list[str]:
        """Kahn's algorithm. Raises ValueError on a cycle. Stable: file order breaks ties."""
        indegree = {tid: len(t.depends_on) for tid, t in self.tasks.items()}
        dependents: dict[str, list[str]] = {tid: [] for tid in self.tasks}
        for tid, task in self.tasks.items():
            for dep in task.depends_on:
                dependents[dep].append(tid)
        ready = [tid for tid in self.tasks if indegree[tid] == 0]
        order: list[str] = []
        while ready:
            current = ready.pop(0)
            order.append(current)
            for child in dependents[current]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
        if len(order) != len(self.tasks):
            stuck = sorted(set(self.tasks) - set(order))
            raise ValueError(f"dependency cycle among tasks: {stuck}")
        return order


class TaskGraphError(ValueError):
    pass


def load_graph(path: Path, registry: Registry, root: Path) -> TaskGraph:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    errors: list[str] = []
    tasks: dict[str, Task] = {}

    for entry in raw.get("tasks") or []:
        tid = str(entry.get("id", ""))
        if not TASK_ID.match(tid):
            errors.append(f"invalid task id {tid!r}")
            continue
        if tid in tasks:
            errors.append(f"duplicate task id {tid}")
        agent_id = str(entry.get("agent", "")).zfill(2)
        if agent_id not in registry.agents:
            errors.append(f"{tid}: unknown agent {entry.get('agent')!r}")
        gate = entry.get("approval_gate")
        if gate is not None and gate not in VALID_GATES:
            errors.append(f"{tid}: invalid approval_gate {gate!r}")
        tier = entry.get("tier")
        if tier is not None and tier not in VALID_TIERS:
            errors.append(f"{tid}: invalid tier {tier!r}")
        for rel in entry.get("inputs") or []:
            resolved = (root / rel).resolve()
            if root.resolve() not in resolved.parents and resolved != root.resolve():
                errors.append(f"{tid}: input {rel!r} escapes the repository")
        if not str(entry.get("instructions", "")).strip():
            errors.append(f"{tid}: instructions are empty")
        tasks[tid] = Task(
            id=tid,
            agent=agent_id,
            title=str(entry.get("title", tid)),
            instructions=str(entry.get("instructions", "")).strip(),
            depends_on=tuple(str(d) for d in entry.get("depends_on") or ()),
            inputs=tuple(entry.get("inputs") or ()),
            approval_gate=gate,
            tier=tier,
            max_output_tokens=entry.get("max_output_tokens"),
        )

    for task in tasks.values():
        for dep in task.depends_on:
            if dep not in tasks:
                errors.append(f"{task.id}: depends on unknown task {dep!r}")
            if dep == task.id:
                errors.append(f"{task.id}: depends on itself")

    if errors:
        raise TaskGraphError("; ".join(errors))

    graph = TaskGraph(str(raw.get("graph", path.stem)), str(raw.get("description", "")), tasks)
    try:
        graph.topological_order()
    except ValueError as exc:
        raise TaskGraphError(str(exc)) from exc
    return graph

"""Execute a task graph: dependencies, parallelism, approval gates, token budgets, logging.

Everything a run does is written under runs/<run-id>/:
  state.json      status of every task (resumable)
  approvals.json  founder approvals (written by `kav approve`)
  log.jsonl       one line per event — the only evidence that an agent ran
  outputs/        one markdown file per completed task
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import threading
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from pathlib import Path

import yaml

from .providers import Completion, estimate_tokens, make_provider
from .registry import Registry, render_prompt
from .tasks import Task, TaskGraph

PENDING, AWAITING, RUNNING, DONE = "pending", "awaiting_approval", "running", "completed"
FAILED, BLOCKED, OVER_BUDGET = "failed", "blocked", "budget_exceeded"
RETRYABLE = {FAILED, BLOCKED, OVER_BUDGET}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def new_run_id(graph_name: str) -> str:
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{graph_name}"


def git_state(root: Path) -> dict:
    def git(*args: str) -> str | None:
        try:
            out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10)
            return out.stdout.strip() if out.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    commit = git("rev-parse", "HEAD")
    dirty = git("status", "--porcelain")
    return {"commit": commit, "dirty": bool(dirty) if dirty is not None else None}


def load_config(root: Path) -> dict:
    return yaml.safe_load((root / "config" / "models.yaml").read_text(encoding="utf-8"))


class Runner:
    def __init__(self, root: Path, registry: Registry, graph: TaskGraph, graph_path: Path,
                 provider_name: str = "mock", run_id: str | None = None) -> None:
        self.root = root
        self.registry = registry
        self.graph = graph
        self.config = load_config(root)
        self.lock = threading.Lock()

        self.run_id = run_id or new_run_id(graph.name)
        self.run_dir = root / "runs" / self.run_id
        self.outputs = self.run_dir / "outputs"
        self.outputs.mkdir(parents=True, exist_ok=True)
        self.state_path = self.run_dir / "state.json"
        self.log_path = self.run_dir / "log.jsonl"

        if self.state_path.exists():  # resume
            self.state = json.loads(self.state_path.read_text())
            if self.state["provider"] != provider_name:
                raise ValueError(f"run {self.run_id} used provider {self.state['provider']!r}; "
                                 f"start a new run to switch providers")
            for record in self.state["tasks"].values():
                if record["status"] in RETRYABLE | {AWAITING, RUNNING}:
                    record["status"] = PENDING
        else:
            self.state = {
                "run_id": self.run_id,
                "graph": graph.name,
                "graph_path": str(graph_path.relative_to(root)),
                "provider": provider_name,
                "created": now(),
                "git": git_state(root),
                "tokens_used": 0,
                "tasks": {tid: {"status": PENDING} for tid in graph.topological_order()},
            }
        self.provider = make_provider(provider_name, self.config["execution"]["request_timeout_seconds"])
        self.reserved = 0
        self._save()
        self._log("run_start", provider=provider_name, git=self.state["git"])

    # ---------- persistence ----------
    def _save(self) -> None:
        self.state_path.write_text(json.dumps(self.state, indent=2))

    def _log(self, event: str, **fields) -> None:
        line = json.dumps({"ts": now(), "run": self.run_id, "event": event, **fields})
        with self.lock:
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")

    def approvals(self) -> dict:
        path = self.run_dir / "approvals.json"
        return json.loads(path.read_text()) if path.exists() else {}

    # ---------- prompt assembly ----------
    def _model_for(self, task: Task) -> str:
        tier = task.tier or self.registry.get(task.agent).tier
        return self.config["tiers"][tier]

    def _user_message(self, task: Task) -> str:
        limit = self.config["budgets"]["max_context_chars_per_input"]
        parts = [
            f"# Task {task.id}: {task.title}",
            f"Run: {self.run_id} · Graph: {self.graph.name} · Git: {self.state['git']}",
            "## Instructions",
            task.instructions,
        ]
        for rel in task.inputs:
            path = self.root / rel
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="replace")
                note = "" if len(text) <= limit else f"\n[truncated at {limit} chars]"
                parts.append(f"## Input file: {rel}\n```\n{text[:limit]}\n```{note}")
            else:
                parts.append(f"## Input file: {rel}\n(MISSING — say so; do not invent its contents)")
        for dep in task.depends_on:
            out = self.outputs / f"{dep}.md"
            text = out.read_text(encoding="utf-8")[:limit] if out.exists() else "(missing)"
            parts.append(f"## Output of upstream task {dep}\n{text}")
        return "\n\n".join(parts)

    # ---------- budget ----------
    def _reserve(self, task_id: str, estimate: int) -> bool:
        cap = int(self.config["budgets"]["max_total_tokens_per_run"])
        with self.lock:
            if self.state["tokens_used"] + self.reserved + estimate > cap:
                return False
            self.reserved += estimate
            return True

    def _settle(self, estimate: int, actual: int) -> None:
        with self.lock:
            self.reserved -= estimate
            self.state["tokens_used"] += actual

    def _cost(self, model: str | None, c: Completion) -> float | None:
        price = (self.config.get("prices") or {}).get(model or "", {})
        if not price or price.get("input") is None or price.get("output") is None:
            return None
        return round((c.input_tokens * price["input"] + c.output_tokens * price["output"]) / 1e6, 6)

    # ---------- execution ----------
    def _execute(self, task: Task) -> str:
        agent = self.registry.get(task.agent)
        system = render_prompt(self.registry, agent)
        user = self._user_message(task)
        model = self._model_for(task)
        max_out = int(task.max_output_tokens or self.config["budgets"]["max_output_tokens_per_task"])
        estimate = estimate_tokens(system + user) + max_out
        if not self._reserve(task.id, estimate):
            self._log("budget_exceeded", task=task.id, estimate=estimate,
                      used=self.state["tokens_used"])
            return OVER_BUDGET

        prompt_sha = hashlib.sha256((system + "\x00" + user).encode()).hexdigest()
        self._log("task_start", task=task.id, agent=agent.id, model=model, prompt_sha256=prompt_sha)
        try:
            completion = self.provider.complete(system, user, model, max_out)
        except Exception as exc:  # recorded, never swallowed
            self._settle(estimate, 0)
            self._log("task_failed", task=task.id, agent=agent.id, error=str(exc)[:500])
            return FAILED
        self._settle(estimate, completion.input_tokens + completion.output_tokens)

        header = {
            "task": task.id, "agent": agent.id, "run": self.run_id,
            "provider": self.provider.name, "model": completion.model,
            "status": "draft", "claims_reviewed_by": None,
        }
        out_path = self.outputs / f"{task.id}.md"
        out_path.write_text("---\n" + yaml.safe_dump(header, sort_keys=False) + "---\n\n" + completion.text,
                            encoding="utf-8")
        self._log(
            "task_completed", task=task.id, agent=agent.id, provider=self.provider.name,
            model=completion.model, input_tokens=completion.input_tokens,
            output_tokens=completion.output_tokens, latency_ms=completion.latency_ms,
            cost_usd=self._cost(completion.model, completion),
            output=str(out_path.relative_to(self.root)),
        )
        return DONE

    def run(self) -> dict:
        tasks = self.graph.tasks
        status = {tid: rec["status"] for tid, rec in self.state["tasks"].items()}
        approvals = self.approvals()
        max_workers = int(self.config["execution"]["max_parallel_tasks"])
        running: dict[Future, str] = {}

        def set_status(tid: str, value: str) -> None:
            status[tid] = value
            self.state["tasks"][tid]["status"] = value
            self._save()

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            while True:
                progressed = False
                for tid in self.graph.topological_order():
                    if status[tid] != PENDING:
                        continue
                    deps = [status[d] for d in tasks[tid].depends_on]
                    # Downstream of an un-approved task simply waits (stays pending).
                    if any(s in {FAILED, BLOCKED, OVER_BUDGET} for s in deps):
                        set_status(tid, BLOCKED)
                        self._log("task_blocked", task=tid, waiting_on=list(tasks[tid].depends_on))
                        progressed = True
                        continue
                    if not all(s == DONE for s in deps):
                        continue
                    gate = tasks[tid].approval_gate
                    if gate and tid not in approvals:
                        set_status(tid, AWAITING)
                        self._log("awaiting_approval", task=tid, gate=gate)
                        progressed = True
                        continue
                    if len(running) >= max_workers:
                        continue
                    set_status(tid, RUNNING)
                    running[pool.submit(self._execute, tasks[tid])] = tid
                    progressed = True

                if running:
                    finished, _ = wait(list(running), return_when=FIRST_COMPLETED)
                    for fut in finished:
                        set_status(running.pop(fut), fut.result())
                    continue
                if not progressed:
                    break

        self._log("run_end", tokens_used=self.state["tokens_used"],
                  summary={s: sum(1 for v in status.values() if v == s) for s in set(status.values())})
        self._save()
        return status


def approve(root: Path, run_id: str, task_id: str, approver: str, note: str = "") -> dict:
    run_dir = root / "runs" / run_id
    state = json.loads((run_dir / "state.json").read_text())
    if task_id not in state["tasks"]:
        raise KeyError(f"task {task_id} not in run {run_id}")
    path = run_dir / "approvals.json"
    approvals = json.loads(path.read_text()) if path.exists() else {}
    approvals[task_id] = {"approved_by": approver, "approved_at": now(), "note": note}
    path.write_text(json.dumps(approvals, indent=2))
    with (run_dir / "log.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": now(), "run": run_id, "event": "approved",
                             "task": task_id, "approved_by": approver, "note": note}) + "\n")
    return approvals[task_id]

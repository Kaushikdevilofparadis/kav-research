"""End-to-end tests of the orchestrator on a throwaway copy of the repository."""

import json
import shutil
from pathlib import Path

import pytest
import yaml

from kavos.registry import load_registry
from kavos.runner import Runner, approve
from kavos.tasks import TaskGraphError, load_graph

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def lab(tmp_path):
    for name in ("agents", "config", "research", "tasks"):
        shutil.copytree(ROOT / name, tmp_path / name)
    return tmp_path


def write_graph(lab, tasks):
    path = lab / "tasks" / "t.yaml"
    path.write_text(yaml.safe_dump({"graph": "t", "tasks": tasks}))
    return path


def run(lab, path, run_id=None):
    reg = load_registry(lab)
    graph = load_graph(path, reg, lab)
    runner = Runner(lab, reg, graph, path, "mock", run_id)
    return runner, runner.run()


def events(runner):
    return [json.loads(l) for l in runner.log_path.read_text().splitlines()]


def test_day001_graph_dry_run_stops_at_gates(lab):
    path = lab / "tasks" / "day001.yaml"
    runner, status = run(lab, path)
    assert status["H3-experiment-harness"] == "awaiting_approval"
    assert status["H3-scientific-review"] == "pending"      # waits behind the gate
    assert status["H2-architecture-spec"] == "completed"
    out = (runner.outputs / "H2-architecture-spec.md").read_text()
    assert "provider: mock" in out and "MOCK OUTPUT" in out


def test_dependencies_respected_and_outputs_chained(lab):
    path = write_graph(lab, [
        {"id": "a", "agent": "06", "instructions": "x"},
        {"id": "b", "agent": "07", "instructions": "y", "depends_on": ["a"]},
    ])
    runner, status = run(lab, path)
    assert status == {"a": "completed", "b": "completed"}
    starts = [e["task"] for e in events(runner) if e["event"] == "task_start"]
    assert starts == ["a", "b"]


def test_cycle_rejected(lab):
    path = write_graph(lab, [
        {"id": "a", "agent": "06", "instructions": "x", "depends_on": ["b"]},
        {"id": "b", "agent": "07", "instructions": "y", "depends_on": ["a"]},
    ])
    with pytest.raises(TaskGraphError, match="cycle"):
        load_graph(path, load_registry(lab), lab)


def test_input_outside_repo_rejected(lab):
    path = write_graph(lab, [{"id": "a", "agent": "06", "instructions": "x", "inputs": ["../../etc/passwd"]}])
    with pytest.raises(TaskGraphError, match="escapes"):
        load_graph(path, load_registry(lab), lab)


def test_approval_gate_then_resume(lab):
    path = write_graph(lab, [
        {"id": "draft", "agent": "17", "instructions": "x"},
        {"id": "post", "agent": "18", "instructions": "y", "depends_on": ["draft"], "approval_gate": "G1"},
    ])
    runner, status = run(lab, path)
    assert status["post"] == "awaiting_approval"
    approve(lab, runner.run_id, "post", "founder", "ok")
    runner2, status2 = run(lab, path, runner.run_id)
    assert status2["post"] == "completed"
    assert any(e["event"] == "approved" for e in events(runner2))


def test_budget_stops_before_call(lab):
    cfg = yaml.safe_load((lab / "config" / "models.yaml").read_text())
    cfg["budgets"]["max_total_tokens_per_run"] = 10
    (lab / "config" / "models.yaml").write_text(yaml.safe_dump(cfg))
    path = write_graph(lab, [
        {"id": "a", "agent": "06", "instructions": "x"},
        {"id": "b", "agent": "07", "instructions": "y", "depends_on": ["a"]},
    ])
    runner, status = run(lab, path)
    assert status == {"a": "budget_exceeded", "b": "blocked"}
    assert not any(e["event"] == "task_start" for e in events(runner))


def test_unpriced_models_report_null_cost(lab):
    path = write_graph(lab, [{"id": "a", "agent": "06", "instructions": "x"}])
    runner, _ = run(lab, path)
    done = [e for e in events(runner) if e["event"] == "task_completed"][0]
    assert done["cost_usd"] is None and done["provider"] == "mock" and done["model"] is None


def test_live_provider_refuses_without_key(lab, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    path = write_graph(lab, [{"id": "a", "agent": "06", "instructions": "x"}])
    reg = load_registry(lab)
    with pytest.raises(Exception, match="ANTHROPIC_API_KEY"):
        Runner(lab, reg, load_graph(path, reg, lab), path, "anthropic")


def test_parallel_independent_tasks(lab):
    path = write_graph(lab, [{"id": f"t{i}", "agent": "02", "instructions": "x"} for i in range(6)])
    _, status = run(lab, path)
    assert set(status.values()) == {"completed"}

"""`kav` command-line interface."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from .paths import repo_root
from .registry import RegistryError, load_registry, render_all
from .runner import Runner, approve, git_state
from .tasks import TaskGraphError, load_graph


def cmd_agents(args, root):
    registry = load_registry(root)
    if args.action == "list":
        for division_key, division_name in registry.divisions.items():
            members = [a for a in registry.agents.values() if a.division == division_key]
            if members:
                print(f"\n{division_name}")
                for a in members:
                    print(f"  {a.id}  {a.name:<38} tier={a.tier:<9} reviewer={a.reviewed_by}")
        print(f"\n{len(registry.agents)} roles defined (specifications — not deployed processes).")
    elif args.action == "show":
        a = registry.get(args.agent_id)
        print((root / "agents" / "prompts" / a.prompt_filename).read_text())
    elif args.action == "render":
        changed = render_all(root, registry, write=True)
        print(f"rendered {len(registry.agents)} prompts; {len(changed)} changed")
    return 0


def cmd_validate(args, root):
    ok = True
    try:
        registry = load_registry(root)
        print(f"registry ok: {len(registry.agents)} agents")
    except RegistryError as exc:
        print(f"registry INVALID: {exc}")
        return 1
    stale = render_all(root, registry, write=False)
    if stale:
        ok = False
        print(f"prompts out of date (run `kav agents render`): {stale}")
    else:
        print("prompts in sync")
    for graph_path in sorted((root / "tasks").glob("*.yaml")):
        try:
            g = load_graph(graph_path, registry, root)
            print(f"graph ok: {graph_path.name} ({len(g.tasks)} tasks)")
        except TaskGraphError as exc:
            ok = False
            print(f"graph INVALID: {graph_path.name}: {exc}")
    return 0 if ok else 1


def cmd_run(args, root):
    registry = load_registry(root)
    graph_path = Path(args.graph).resolve()
    graph = load_graph(graph_path, registry, root)
    if args.provider != "mock":
        print(f"LIVE RUN with provider={args.provider}. Token budget: config/models.yaml.", file=sys.stderr)
    runner = Runner(root, registry, graph, graph_path, args.provider, args.resume)
    status = runner.run()
    print(f"run: {runner.run_id}")
    for tid in graph.topological_order():
        print(f"  {status[tid]:<18} {tid}  (agent {graph.tasks[tid].agent})")
    print(f"tokens used: {runner.state['tokens_used']}  provider: {args.provider}")
    if args.provider == "mock":
        print("NOTE: mock run — outputs are placeholders, not research. No agent has executed.")
    return 0 if all(s == "completed" for s in status.values()) else 2


def cmd_status(args, root):
    run_dir = root / "runs" / args.run_id
    state = json.loads((run_dir / "state.json").read_text())
    counts = Counter(rec["status"] for rec in state["tasks"].values())
    print(json.dumps({"run": state["run_id"], "provider": state["provider"], "git": state["git"],
                      "tokens_used": state["tokens_used"], "counts": counts}, indent=2))
    for tid, rec in state["tasks"].items():
        print(f"  {rec['status']:<18} {tid}")
    return 0


def cmd_approve(args, root):
    rec = approve(root, args.run_id, args.task_id, args.by, args.note)
    print(f"approved {args.task_id} in {args.run_id}: {rec}")
    print(f"continue with: kav run <graph> --provider <same> --resume {args.run_id}")
    return 0


def cmd_record(args, root):
    """Record a task executed outside kavos (e.g. a tool-using agent session) as evidence."""
    import datetime as dt
    run_dir = root / "runs" / args.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "run": args.run_id, "event": "external_task_" + args.status, "task": args.task_id,
        "agent": args.agent.zfill(2), "provider": args.executor, "model": args.model,
        "total_tokens": args.tokens, "duration_s": args.duration, "tool_calls": args.tool_calls,
        "outputs": args.output or [], "note": args.note,
    }
    with (run_dir / "log.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    print(json.dumps(entry))
    return 0


def cmd_env(args, root):
    import cryptography
    import yaml
    print(json.dumps({
        "kavos": __version__, "python": platform.python_version(), "platform": platform.platform(),
        "pyyaml": yaml.__version__, "cryptography": cryptography.__version__, "git": git_state(root),
    }, indent=2))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="kav", description="KAV Research OS")
    parser.add_argument("--version", action="version", version=f"kavos {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("agents", help="list / show / render agent roles")
    p.add_argument("action", choices=["list", "show", "render"])
    p.add_argument("agent_id", nargs="?")
    p.set_defaults(func=cmd_agents)

    p = sub.add_parser("validate", help="validate registry, prompts and task graphs")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("run", help="execute a task graph")
    p.add_argument("graph")
    p.add_argument("--provider", default="mock", choices=["mock", "anthropic"])
    p.add_argument("--resume", metavar="RUN_ID")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("status", help="show a run's task states")
    p.add_argument("run_id")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("approve", help="founder approval for a gated task")
    p.add_argument("run_id")
    p.add_argument("task_id")
    p.add_argument("--by", default="founder")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("record", help="log a task executed by an external agent session")
    p.add_argument("run_id")
    p.add_argument("task_id")
    p.add_argument("--agent", required=True)
    p.add_argument("--executor", required=True, help="e.g. claude-agent-tool")
    p.add_argument("--model", default=None)
    p.add_argument("--status", default="completed", choices=["completed", "failed", "partial"])
    p.add_argument("--tokens", type=int, default=None)
    p.add_argument("--duration", type=float, default=None)
    p.add_argument("--tool-calls", type=int, default=None)
    p.add_argument("--output", action="append")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("env", help="print environment for experiment records")
    p.set_defaults(func=cmd_env)

    args = parser.parse_args(argv)
    if args.command == "agents" and args.action == "show" and not args.agent_id:
        parser.error("agents show needs an agent id, e.g. `kav agents show 07`")
    return args.func(args, repo_root())


if __name__ == "__main__":
    raise SystemExit(main())

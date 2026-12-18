import argparse
import datetime
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

from .files import UnsafePathError
from .grader import Grader, TaskResult
from .providers import AgentProvider, AnthropicProvider, NullProvider, ReferenceProvider
from .tasks import TASKS_DIR, load_tasks

BOARD_START = "<!-- leaderboard:start -->"
BOARD_END = "<!-- leaderboard:end -->"


def make_provider(args):
    if args.provider == "reference":
        return ReferenceProvider()
    if args.provider == "null":
        return NullProvider()
    if args.provider == "anthropic":
        return AnthropicProvider(model=args.model, effort=args.effort)
    if not args.agent_cmd:
        raise SystemExit("--agent-cmd is required with --provider agent")
    return AgentProvider(args.agent_cmd, label=args.label)


def cmd_list(args):
    for task in load_tasks(args.tasks_dir):
        print(f"{task.id:24} {task.module:24} {','.join(task.odoo_versions):10} {task.title}")


def keep_module(src: Path, target: Path) -> None:
    """Copy a generated module for later review; a previous copy is replaced, not merged."""
    if target.is_dir():
        shutil.rmtree(target)
    # symlinks=True: a link made by an agent is copied as a link, never followed out of its folder.
    shutil.copytree(src, target, symlinks=True)


def cmd_run(args):
    tasks = load_tasks(args.tasks_dir, args.task or None)
    tasks = [t for t in tasks if args.odoo in t.odoo_versions]
    if not tasks:
        raise SystemExit(f"no task for Odoo {args.odoo}")
    provider = make_provider(args)
    results = []
    with Grader(args.odoo, image=args.image) as grader:
        for task in tasks:
            with tempfile.TemporaryDirectory(prefix="ocb-gen-") as tmp:
                dest = Path(tmp)
                try:
                    gen = provider.generate(task, args.odoo, dest)
                except UnsafePathError as exc:
                    gen = None
                    note, meta = f"unsafe answer: {exc}", {}
                else:
                    note, meta = gen.note, gen.meta
                if args.keep and (dest / task.module).is_dir():
                    keep_module(dest / task.module, args.keep / task.id / task.module)
                if gen and gen.ok:
                    result = grader.grade(task, dest / task.module)
                else:
                    result = TaskResult(task.id, False, False, 0, 0, 0, 0.0, "")
                row = {**result.to_dict(), "note": note, "generation": meta}
            results.append(row)
            status = "PASS" if row["passed"] else "FAIL"
            print(f"{status} {task.id}: {row['tests_total']} tests, {row['tests_failed']} failed, "
                  f"{row['tests_errors']} errors {note}".rstrip(), flush=True)
            if args.verbose and not row["passed"]:
                print(row["log_tail"], flush=True)
    solved = sum(r["passed"] for r in results)
    report = {
        "provider": provider.name,
        "label": provider.label(),
        "odoo": args.odoo,
        "date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "solved": solved,
        "total": len(results),
        "tasks": results,
    }
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-z0-9.]+", "-", f"{report['label']}-{args.odoo}".lower()).strip("-")
        path = args.out / f"{slug}.json"
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"results: {path}")
    print(f"{provider.label()} on Odoo {args.odoo}: {solved}/{len(results)} tasks solved")
    if args.expect is not None and solved != args.expect:
        sys.exit(f"expected {args.expect} solved tasks, got {solved}")


def leaderboard_markdown(results_dir: Path) -> str:
    reports = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(results_dir.glob("*.json"))]
    reports = [r for r in reports if r["provider"] not in ("reference", "null")]
    if not reports:
        return "_No results yet._"
    reports.sort(key=lambda r: (-r["solved"] / r["total"], r["label"]))
    lines = ["| # | Model / agent | Odoo | Solved | Date |", "|---|---|---|---|---|"]
    for rank, r in enumerate(reports, 1):
        pct = round(100 * r["solved"] / r["total"])
        lines.append(f"| {rank} | {r['label']} | {r['odoo']} | {r['solved']}/{r['total']} ({pct} %) | {r['date'][:10]} |")
    return "\n".join(lines)


def cmd_leaderboard(args):
    board = leaderboard_markdown(args.results)
    if not args.readme:
        print(board)
        return
    text = args.readme.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(BOARD_START) + ".*?" + re.escape(BOARD_END), re.DOTALL)
    if not pattern.search(text):
        raise SystemExit(f"{args.readme}: leaderboard markers not found")
    text = pattern.sub(lambda _: f"{BOARD_START}\n{board}\n{BOARD_END}", text)
    args.readme.write_text(text, encoding="utf-8")


def make_parser():
    parser = argparse.ArgumentParser(prog="odoo-code-bench", description="Benchmark LLMs and coding agents on Odoo module tasks.")
    parser.add_argument("--tasks-dir", type=Path, default=TASKS_DIR)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list the tasks").set_defaults(func=cmd_list)

    run = sub.add_parser("run", help="generate a module for each task and grade it in Docker")
    run.add_argument("--provider", choices=["reference", "null", "anthropic", "agent"], required=True)
    run.add_argument("--model", default="claude-opus-5-5", help="model id (anthropic provider)")
    run.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    run.add_argument("--agent-cmd", help='agent command, e.g. "claude -p @{prompt_file}"')
    run.add_argument("--label", help="name shown in the leaderboard (agent provider)")
    run.add_argument("--odoo", default="19.0")
    run.add_argument("--image", help="Odoo Docker image (default odoo:<major>)")
    run.add_argument("--task", action="append", help="only this task id (repeatable)")
    run.add_argument("--out", type=Path, help="folder for the JSON results")
    run.add_argument("--keep", type=Path, help="copy each generated module to <KEEP>/<task id>/ for review")
    run.add_argument("--expect",type=int, help="exit with an error unless exactly N tasks are solved")
    run.add_argument("--verbose", action="store_true", help="print the end of the Odoo log of failed tasks")
    run.set_defaults(func=cmd_run)

    board = sub.add_parser("leaderboard", help="build the leaderboard from JSON results")
    board.add_argument("--results", type=Path, default=Path("results"))
    board.add_argument("--readme", type=Path, help="update this README between the leaderboard markers")
    board.set_defaults(func=cmd_leaderboard)
    return parser


def main(argv=None):
    args = make_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()

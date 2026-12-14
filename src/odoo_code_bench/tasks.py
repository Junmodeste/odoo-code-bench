"""Benchmark tasks: tasks/<id>/ holds task.json, prompt.md, bench/ (hidden tests addon) and reference/."""

import json
from dataclasses import dataclass
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parents[2] / "tasks"


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    module: str
    odoo_versions: tuple[str, ...]
    root: Path

    @property
    def prompt(self) -> str:
        return (self.root / "prompt.md").read_text(encoding="utf-8")

    @property
    def bench_module(self) -> str:
        return f"{self.module}_bench"

    @property
    def bench_dir(self) -> Path:
        return self.root / "bench" / self.bench_module

    @property
    def reference_dir(self) -> Path:
        return self.root / "reference" / self.module


def load_tasks(tasks_dir: Path = TASKS_DIR, only: list[str] | None = None) -> list[Task]:
    tasks = []
    for meta_file in sorted(tasks_dir.glob("*/task.json")):
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        task = Task(
            id=meta_file.parent.name,
            title=meta["title"],
            module=meta["module"],
            odoo_versions=tuple(meta["odoo_versions"]),
            root=meta_file.parent,
        )
        if not only or task.id in only:
            tasks.append(task)
    if only and len(tasks) != len(set(only)):
        missing = set(only) - {t.id for t in tasks}
        raise SystemExit(f"unknown task(s): {', '.join(sorted(missing))}")
    return tasks

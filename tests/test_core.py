import json

import pytest

from odoo_code_bench.cli import leaderboard_markdown, make_parser
from odoo_code_bench.files import UnsafePathError, extract_files, write_files
from odoo_code_bench.grader import is_pass, parse_log
from odoo_code_bench.tasks import load_tasks

ANSWER = """Here is the module.

```file:library_book/__manifest__.py
{"name": "Library"}
```

```file:library_book/models/book.py
x = 1
```
"""


def test_extract_files():
    files = extract_files(ANSWER, "library_book")
    assert files == {
        "library_book/__manifest__.py": '{"name": "Library"}\n',
        "library_book/models/book.py": "x = 1\n",
    }


@pytest.mark.parametrize("path", [
    "/etc/passwd",
    "C:/Windows/x.py",
    "library_book/../../evil.py",
    "other_module/__init__.py",
    "library_book",
    "..\\library_book\\x.py",
])
def test_unsafe_paths_are_refused(path):
    with pytest.raises(UnsafePathError):
        extract_files(f"```file:{path}\nx\n```\n", "library_book")


def test_write_files(tmp_path):
    write_files(extract_files(ANSWER, "library_book"), tmp_path)
    assert (tmp_path / "library_book" / "models" / "book.py").read_text() == "x = 1\n"


def test_parse_log():
    ok = "... odoo.tests.result: 0 failed, 0 error(s) of 5 tests when loading database 'x'"
    assert parse_log(ok) == (True, 5, 0, 0)
    assert is_pass(5, 0, 0)
    assert parse_log("1 failed, 2 error(s) of 5 tests")[1:] == (5, 1, 2)
    assert not is_pass(5, 1, 0)
    # "0 tests" also exits 0: it must never count as a pass
    assert not is_pass(*parse_log("0 failed, 0 error(s) of 0 tests")[1:])
    assert parse_log("Failed to load registry") == (False, 0, 0, 0)


def test_tasks_are_complete():
    tasks = load_tasks()
    assert len(tasks) >= 5
    for task in tasks:
        assert task.prompt.strip()
        assert (task.bench_dir / "__manifest__.py").is_file()
        assert (task.reference_dir / "__manifest__.py").is_file()
        manifest = (task.bench_dir / "__manifest__.py").read_text(encoding="utf-8")
        assert f'"{task.module}"' in manifest, task.id


def test_leaderboard(tmp_path):
    for label, solved in (("model-a", 3), ("model-b", 5), ("reference", 5)):
        report = {"provider": "x" if label != "reference" else "reference", "label": label, "odoo": "19.0",
                  "solved": solved, "total": 5, "date": "2026-12-14T00:00:00+00:00", "tasks": []}
        (tmp_path / f"{label}.json").write_text(json.dumps(report))
    board = leaderboard_markdown(tmp_path).splitlines()
    assert board[2].startswith("| 1 | model-b")
    assert board[3].startswith("| 2 | model-a")
    assert not any("reference" in line for line in board)


def test_parser():
    args = make_parser().parse_args(["run", "--provider", "reference", "--task", "01_library_book"])
    assert args.odoo == "19.0" and args.task == ["01_library_book"]

"""Install a candidate module with the hidden tests addon in Docker and score the result.

The candidate code is untrusted: it only runs inside throwaway containers on an internal
Docker network (no internet), with a read-only mount, CPU/memory limits and a timeout.
"""

import re
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from .tasks import Task

RESULT_LINE = re.compile(r"(\d+) failed, (\d+) error\(s\) of (\d+) tests")
INSTALL_ERROR = re.compile(
    r"Failed to load registry|odoo\.modules\.loading: .*(?:failed|Some modules)|ParseError|"
    r"module .* (?:not installable|has unmet dependencies)|Traceback \(most recent call last\)"
)
LOG_TAIL_LINES = 40


@dataclass
class TaskResult:
    task: str
    passed: bool
    installed: bool
    tests_total: int
    tests_failed: int
    tests_errors: int
    seconds: float
    log_tail: str

    def to_dict(self) -> dict:
        return asdict(self)


def parse_log(log: str) -> tuple[bool, int, int, int]:
    """Return (install_ok, total, failed, errors). No result line means nothing ran."""
    matches = RESULT_LINE.findall(log)
    if not matches:
        return False, 0, 0, 0
    failed, errors, total = (int(x) for x in matches[-1])
    install_ok = not INSTALL_ERROR.search(log) or total > 0
    return install_ok, total, failed, errors


def is_pass(total: int, failed: int, errors: int) -> bool:
    # "0 tests" exits 0 too: an empty run is a failure, never a pass.
    return total > 0 and failed == 0 and errors == 0


def _run(cmd: list[str], timeout: int | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, check=check)


class Grader:
    """One Postgres container per run; one fresh database per task."""

    def __init__(self, odoo_version: str, image: str | None = None, timeout: int = 900):
        self.odoo_version = odoo_version
        self.image = image or f"odoo:{odoo_version.split('.')[0]}"
        self.timeout = timeout
        tag = uuid.uuid4().hex[:8]
        self.network = f"ocb-net-{tag}"
        self.db_container = f"ocb-db-{tag}"

    def __enter__(self):
        _run(["docker", "network", "create", "--internal", self.network])
        _run(["docker", "run", "-d", "--name", self.db_container, "--network", self.network,
              "-e", "POSTGRES_USER=odoo", "-e", "POSTGRES_PASSWORD=odoo", "-e", "POSTGRES_DB=postgres",
              "postgres:16"])
        for _ in range(60):
            if _run(["docker", "exec", self.db_container, "pg_isready", "-U", "odoo"], check=False).returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("postgres did not start")
        return self

    def __exit__(self, *exc):
        _run(["docker", "rm", "-f", self.db_container], check=False)
        _run(["docker", "network", "rm", self.network], check=False)

    def grade(self, task: Task, module_dir: Path) -> TaskResult:
        start = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="ocb-") as tmp:
            addons = Path(tmp)
            if module_dir.is_dir():
                shutil.copytree(module_dir, addons / task.module,
                                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copytree(task.bench_dir, addons / task.bench_module)
            # tempfile makes the folder 0700: the container's odoo user could not read it on Linux.
            for path in [addons, *addons.rglob("*")]:
                path.chmod(0o755 if path.is_dir() else 0o644)
            db = f"ocb_{task.id}_{uuid.uuid4().hex[:6]}"
            name = f"ocb-odoo-{uuid.uuid4().hex[:8]}"
            cmd = [
                "docker", "run", "--rm", "--name", name, "--network", self.network,
                "--memory", "3g", "--cpus", "2", "--pids-limit", "512",
                "-e", f"HOST={self.db_container}", "-e", "USER=odoo", "-e", "PASSWORD=odoo",
                "-v", f"{addons}:/mnt/extra-addons:ro",
                self.image, "odoo", "-d", db, "-i", f"{task.module},{task.bench_module}",
                "--test-enable", f"--test-tags=/{task.bench_module}", "--stop-after-init",
            ]
            try:
                proc = _run(cmd, timeout=self.timeout, check=False)
                log = proc.stdout + proc.stderr
            except subprocess.TimeoutExpired as exc:
                _run(["docker", "rm", "-f", name], check=False)
                log = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
                log += "\n[odoo-code-bench] timeout"
            finally:
                _run(["docker", "exec", self.db_container, "dropdb", "-U", "odoo", "--if-exists", db], check=False)
        installed, total, failed, errors = parse_log(log)
        return TaskResult(
            task=task.id,
            passed=is_pass(total, failed, errors),
            installed=installed,
            tests_total=total,
            tests_failed=failed,
            tests_errors=errors,
            seconds=round(time.monotonic() - start, 1),
            log_tail="\n".join(log.splitlines()[-LOG_TAIL_LINES:]),
        )

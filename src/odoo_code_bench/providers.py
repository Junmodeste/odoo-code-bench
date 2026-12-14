"""Providers turn a task prompt into module files.

- reference: the task's own reference solution (the grader must pass it).
- null: an empty answer (the grader must fail it).
- anthropic: a Claude model through the official SDK.
- agent: any coding agent CLI run in a fresh folder (Claude Code, Codex, Aider...).
"""

import shlex
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .files import extract_files, write_files
from .tasks import Task

SYSTEM_PROMPT = """You are an expert Odoo developer. Write a complete, installable Odoo {version} \
Community addon for the task below.

Answer only with the module files. Write each file as a fenced block whose info string is \
"file:" followed by its path, starting with the module folder, for example:

```file:{module}/__manifest__.py
{{"name": "...", "version": "{version}.1.0.0", "depends": ["base"], "license": "LGPL-3"}}
```

Include every file the module needs (manifest, __init__.py files, models, views, security). \
Do not write tests."""


@dataclass
class Generation:
    ok: bool
    note: str = ""
    meta: dict = field(default_factory=dict)


class Provider:
    name = "provider"

    def label(self) -> str:
        return self.name

    def generate(self, task: Task, version: str, dest: Path) -> Generation:
        raise NotImplementedError


class ReferenceProvider(Provider):
    name = "reference"

    def generate(self, task, version, dest):
        shutil.copytree(task.reference_dir, dest / task.module)
        return Generation(ok=True)


class NullProvider(Provider):
    name = "null"

    def generate(self, task, version, dest):
        # An installable module that does nothing: the hidden tests, not the install, must fail it.
        write_files({
            f"{task.module}/__init__.py": "",
            f"{task.module}/__manifest__.py": f'{{"name": "{task.module}", "version": "{version}.1.0.0", '
                                             f'"depends": ["base"], "license": "LGPL-3"}}\n',
        }, dest)
        return Generation(ok=True, note="installable empty module")


class AnthropicProvider(Provider):
    name = "anthropic"

    def __init__(self, model: str, effort: str = "high", max_tokens: int = 64000):
        import anthropic  # optional dependency: pip install "odoo-code-bench[anthropic]"

        self.anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens

    def label(self):
        return f"{self.model} (effort {self.effort})"

    def generate(self, task, version, dest):
        # No server-side fallbacks on purpose: a fallback answers with another model
        # and would put that model's score under this model's name.
        try:
            with self.client.messages.stream(
                model=self.model,
                max_tokens=self.max_tokens,
                system=SYSTEM_PROMPT.format(version=version, module=task.module),
                output_config={"effort": self.effort},
                messages=[{"role": "user", "content": task.prompt}],
            ) as stream:
                message = stream.get_final_message()
        except self.anthropic.APIStatusError as exc:
            return Generation(ok=False, note=f"API error {exc.status_code}")
        except self.anthropic.APIConnectionError:
            return Generation(ok=False, note="API connection error")
        meta = {
            "model": message.model,
            "stop_reason": message.stop_reason,
            "input_tokens": message.usage.input_tokens,
            "output_tokens": message.usage.output_tokens,
        }
        if message.stop_reason == "refusal":
            return Generation(ok=False, note="refusal", meta=meta)
        text = "".join(block.text for block in message.content if block.type == "text")
        files = extract_files(text, task.module)
        write_files(files, dest)
        return Generation(ok=bool(files), note="" if files else "no file block", meta=meta)


class AgentProvider(Provider):
    """Run a coding agent in a fresh folder holding TASK.md; the module must appear in that folder.

    The command is run as given (no shell). {prompt_file} is replaced by the TASK.md path.
    """

    name = "agent"

    def __init__(self, command: str, label: str | None = None, timeout: int = 1800):
        self.argv = shlex.split(command, posix=True)
        self._label = label or self.argv[0]
        self.timeout = timeout

    def label(self):
        return self._label

    def generate(self, task, version, dest):
        prompt_file = dest / "TASK.md"
        instructions = SYSTEM_PROMPT.split("Answer only")[0].format(version=version, module=task.module)
        prompt_file.write_text(
            f"{instructions}\nCreate the module in the folder ./{task.module}/ next to this file. "
            f"Do not write tests.\n\n{task.prompt}",
            encoding="utf-8",
        )
        argv = [arg.replace("{prompt_file}", str(prompt_file)) for arg in self.argv]
        # Without a shell, Windows does not apply PATHEXT: resolve "claude" to claude.cmd and the like.
        argv[0] = shutil.which(argv[0]) or argv[0]
        try:
            proc = subprocess.run(argv, cwd=dest, capture_output=True, text=True, timeout=self.timeout,
                                  encoding="utf-8", errors="replace", check=False)
        except subprocess.TimeoutExpired:
            return Generation(ok=False, note="agent timeout")
        ok = (dest / task.module).is_dir()
        return Generation(ok=ok, note="" if ok else f"no ./{task.module}/ folder (exit {proc.returncode})")

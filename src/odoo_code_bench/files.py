"""Turn a model answer into module files, refusing anything that could escape the module folder."""

import re
from pathlib import Path, PurePosixPath

# A file is a fenced block whose info string is "file:<path>", e.g. ```file:library_book/__manifest__.py
FILE_BLOCK = re.compile(r"^```file:(?P<path>[^\n`]+)\n(?P<body>.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL)
MAX_FILES = 200
MAX_FILE_BYTES = 512 * 1024


class UnsafePathError(ValueError):
    pass


def safe_relative_path(raw: str, module: str) -> PurePosixPath:
    """Return the path inside the module folder, or raise UnsafePathError."""
    path = PurePosixPath(raw.strip().replace("\\", "/"))
    if not path.parts or path.is_absolute() or ":" in path.parts[0]:
        raise UnsafePathError(f"absolute path refused: {raw!r}")
    if any(part in ("..", "") for part in path.parts):
        raise UnsafePathError(f"path outside the module refused: {raw!r}")
    if path.parts[0] != module or len(path.parts) < 2:
        raise UnsafePathError(f"path must start with {module}/: {raw!r}")
    return path


def extract_files(answer: str, module: str) -> dict[str, str]:
    """Map relative path -> content for every file block in the answer (last block wins)."""
    files = {}
    for match in FILE_BLOCK.finditer(answer):
        path = safe_relative_path(match["path"], module)
        body = match["body"]
        if len(body.encode()) > MAX_FILE_BYTES:
            raise UnsafePathError(f"file too large: {path}")
        files[str(path)] = body
    if len(files) > MAX_FILES:
        raise UnsafePathError(f"too many files: {len(files)}")
    return files


def write_files(files: dict[str, str], dest: Path) -> None:
    dest = dest.resolve()
    for rel, body in files.items():
        target = (dest / rel).resolve()
        if dest not in target.parents:  # second guard, after safe_relative_path
            raise UnsafePathError(f"path outside the destination refused: {rel}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8", newline="\n")

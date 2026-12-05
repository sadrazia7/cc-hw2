"""File-backed FIFO coordinated by a lock on a stable inode."""
import fcntl
import os
import tempfile
from contextlib import contextmanager, suppress
from pathlib import Path


def validate(name: str) -> str:
    if not isinstance(name, str) or any(c in name for c in "\r\n"):
        raise ValueError("invalid name")
    stripped = name.strip()
    if not stripped or len(stripped) > 40 or len(stripped.splitlines()) != 1:
        raise ValueError("invalid name")
    stripped.encode("utf-8")
    return stripped


@contextmanager
def locked(path: Path):
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def join(path: str | Path, name: str) -> int:
    name = validate(name)
    path = Path(path)
    with locked(path), path.open("a+", encoding="utf-8") as queue:
        queue.seek(0)
        ticket = sum(1 for _ in queue) + 1
        queue.write(f"{name}\n")
        return ticket


def take(path: str | Path) -> str:
    path = Path(path)
    with locked(path):
        try:
            with path.open(encoding="utf-8") as queue:
                first = queue.readline()
                remaining = queue.read()
        except FileNotFoundError as error:
            raise LookupError("empty") from error
        if not first:
            raise LookupError("empty")
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as replacement:
            temp_path = Path(replacement.name)
            try:
                replacement.write(remaining)
                replacement.close()
                os.replace(temp_path, path)
            finally:
                with suppress(FileNotFoundError):
                    temp_path.unlink()
        return first.rstrip("\n")

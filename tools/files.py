"""File management tools."""
import os
import shutil
from pathlib import Path


def _expand(p: str) -> Path:
    return Path(os.path.expanduser(p)).resolve()


def create_file(path: str, content: str) -> str:
    p = _expand(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} chars to {p}"


def read_file(path: str) -> str:
    p = _expand(path)
    text = p.read_text(encoding="utf-8", errors="replace")
    return text[:8000]


def move_file(src: str, dst: str) -> str:
    s, d = _expand(src), _expand(dst)
    shutil.move(str(s), str(d))
    return f"Moved {s} -> {d}"


def delete_file(path: str) -> str:
    p = _expand(path)
    if p.is_dir():
        shutil.rmtree(p)
    else:
        p.unlink()
    return f"Deleted {p}"


def list_directory(path: str) -> str:
    p = _expand(path)
    entries = sorted(os.listdir(p))
    return "\n".join(entries) or "(empty)"

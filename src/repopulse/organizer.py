"""Workspace cleanup and extension grouping helpers."""

from __future__ import annotations

import fnmatch
import os
import shutil
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from repopulse.scanner import FileMetrics


@dataclass(slots=True)
class CleanCandidate:
    """A cache/temporary file or directory eligible for cleanup."""

    path: Path
    relative_path: str
    is_dir: bool
    size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.relative_path,
            "type": "directory" if self.is_dir else "file",
            "size_bytes": self.size_bytes,
        }


def _path_size(path: Path) -> int:
    if not path.is_dir() or path.is_symlink():
        try:
            return path.stat().st_size
        except OSError:
            return 0
    total = 0
    for child in path.rglob("*"):
        if child.is_file() and not child.is_symlink():
            try:
                total += child.stat().st_size
            except OSError:
                continue
    return total


def find_cleanable_targets(root: Path, config: dict[str, Any]) -> list[CleanCandidate]:
    """Locate temporary files and cache directories matching configured clean targets."""
    root = root.resolve()
    patterns = config.get("clean_targets", [])
    candidates: list[CleanCandidate] = []

    for current_dir, dirs, files in os.walk(root):
        if ".git" in dirs:
            dirs.remove(".git")

        current_path = Path(current_dir)
        matched_dirs: list[str] = []

        for dirname in sorted(dirs):
            if any(fnmatch.fnmatch(dirname, pat) for pat in patterns):
                target = current_path / dirname
                matched_dirs.append(dirname)
                candidates.append(
                    CleanCandidate(
                        path=target,
                        relative_path=target.relative_to(root).as_posix(),
                        is_dir=True,
                        size_bytes=_path_size(target),
                    )
                )

        for dirname in matched_dirs:
            dirs.remove(dirname)

        for filename in sorted(files):
            if any(fnmatch.fnmatch(filename, pat) for pat in patterns):
                target = current_path / filename
                candidates.append(
                    CleanCandidate(
                        path=target,
                        relative_path=target.relative_to(root).as_posix(),
                        is_dir=False,
                        size_bytes=_path_size(target),
                    )
                )

    return candidates


def execute_clean(candidates: list[CleanCandidate], *, dry_run: bool = True) -> dict[str, Any]:
    """Remove cleanable targets unless dry_run is enabled, returning a summary report."""
    removed: list[str] = []
    total_reclaimed = 0

    for item in candidates:
        total_reclaimed += item.size_bytes
        if dry_run:
            removed.append(item.relative_path)
            continue

        if item.is_dir:
            shutil.rmtree(item.path)
        else:
            item.path.unlink()
        removed.append(item.relative_path)

    return {
        "dry_run": dry_run,
        "count": len(removed),
        "reclaimed_bytes": total_reclaimed,
        "targets": [asdict(c) | {"path": c.relative_path} for c in candidates],
    }


def group_by_extension(files: list[FileMetrics]) -> list[dict[str, Any]]:
    """Summarize file counts and sizes grouped by file extension."""
    grouped: dict[str, dict[str, int]] = defaultdict(lambda: {"count": 0, "size_bytes": 0})
    for item in files:
        ext = item.path.suffix.lower() or "(no ext)"
        grouped[ext]["count"] += 1
        grouped[ext]["size_bytes"] += item.size_bytes

    rows = [
        {"extension": ext, "count": data["count"], "size_bytes": data["size_bytes"]}
        for ext, data in grouped.items()
    ]
    return sorted(rows, key=lambda row: row["size_bytes"], reverse=True)

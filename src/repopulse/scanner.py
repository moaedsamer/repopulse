"""Filesystem scanning, ignore filtering, language detection, and line counting."""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import Any

EXTENSION_MAP: dict[str, str] = {
    ".py": "Python",
    ".pyi": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".kt": "Kotlin",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".sh": "Shell",
    ".bash": "Shell",
    ".ps1": "PowerShell",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    ".md": "Markdown",
    ".sql": "SQL",
    ".txt": "Text",
}

COMMENT_PREFIXES: dict[str, tuple[str, ...]] = {
    "Python": ("#",),
    "Shell": ("#",),
    "PowerShell": ("#",),
    "YAML": ("#",),
    "TOML": ("#",),
    "Ruby": ("#",),
    "JavaScript": ("//", "/*", "*"),
    "TypeScript": ("//", "/*", "*"),
    "Go": ("//", "/*", "*"),
    "Rust": ("//", "/*", "*"),
    "Java": ("//", "/*", "*"),
    "C": ("//", "/*", "*"),
    "C++": ("//", "/*", "*"),
    "C#": ("//", "/*", "*"),
    "PHP": ("//", "#", "/*", "*"),
    "CSS": ("/*", "*"),
    "SCSS": ("//", "/*", "*"),
    "SQL": ("--",),
}


@dataclass(slots=True)
class FileMetrics:
    """Metadata and line statistics for a single scanned file."""

    path: Path
    relative_path: Path
    language: str
    size_bytes: int
    total_lines: int
    code_lines: int
    blank_lines: int
    comment_lines: int


def detect_language(path: Path) -> str:
    """Detect programming language based on file extension or well-known filename."""
    name = path.name.lower()
    if name == "dockerfile" or name.startswith("dockerfile.") or name.endswith(".dockerfile"):
        return "Dockerfile"
    if path.name == "Makefile":
        return "Makefile"
    return EXTENSION_MAP.get(path.suffix.lower(), "Unknown")


def _matches_pattern(path: PurePath, pattern: str) -> bool:
    parts = pattern.split("/")
    if "**" not in parts:
        return fnmatch.fnmatch(path.as_posix(), pattern) or fnmatch.fnmatch(path.name, pattern)

    # Each ** can consume zero or more complete path components.
    positions = {0}
    for part in parts:
        if part == "**":
            positions = set(range(min(positions), len(path.parts) + 1))
        else:
            positions = {
                i + 1 for i in positions
                if i < len(path.parts) and fnmatch.fnmatch(path.parts[i], part)
            }
        if not positions:
            return False
    return len(path.parts) in positions


def should_ignore(relative_path: PurePath, config: dict[str, Any]) -> bool:
    """Return True if a relative path matches configured ignore rules."""
    ignore_dirs = set(config.get("ignore_dirs", []))
    ignore_exts = {ext.lower() for ext in config.get("ignore_extensions", [])}
    ignore_patterns = config.get("ignore_patterns", [])

    for part in relative_path.parts[:-1]:
        if part in ignore_dirs:
            return True

    if relative_path.suffix.lower() in ignore_exts:
        return True

    for pattern in ignore_patterns:
        if pattern.endswith("/"):
            directory = pattern.rstrip("/")
            if any(_matches_pattern(p, directory) for p in relative_path.parents if p.parts):
                return True
        elif _matches_pattern(relative_path, pattern):
            return True

    return False


def count_lines(path: Path, language: str) -> tuple[int, int, int, int]:
    """Count total, code, blank, and comment lines for a source file."""
    prefixes = COMMENT_PREFIXES.get(language, ())
    total = 0
    blank = 0
    comments = 0
    code = 0

    with path.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            total += 1
            if line.isspace():
                blank += 1
                continue

            stripped = line.lstrip()
            if prefixes and any(stripped.startswith(prefix) for prefix in prefixes):
                comments += 1
            else:
                code += 1

    return total, code, blank, comments


def scan_repository(
    root: Path,
    config: dict[str, Any],
    *,
    include_hidden: bool = False,
    language_filter: str | None = None,
) -> list[FileMetrics]:
    """Walk a repository directory and collect metrics for all non-ignored files."""
    root = root.resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {root}")

    ignore_dirs = set(config.get("ignore_dirs", []))
    directory_patterns = [p.rstrip("/") for p in config.get("ignore_patterns", []) if p.endswith("/")]
    results: list[FileMetrics] = []

    for current_dir, dirs, files in os.walk(root, followlinks=False):
        current_path = Path(current_dir)
        relative_dir = current_path.relative_to(root)
        dirs[:] = sorted(
            d for d in dirs if d not in ignore_dirs and (include_hidden or not d.startswith("."))
            and not any(_matches_pattern(relative_dir / d, pat) for pat in directory_patterns)
        )

        for filename in sorted(files):
            if not include_hidden and filename.startswith("."):
                continue

            full_path = current_path / filename
            rel_path = full_path.relative_to(root)

            if should_ignore(rel_path, config):
                continue

            language = detect_language(full_path)
            if language_filter and language.lower() != language_filter.lower():
                continue

            size_bytes = full_path.stat().st_size
            total, code, blank, comments = count_lines(full_path, language)

            results.append(
                FileMetrics(
                    path=full_path,
                    relative_path=rel_path,
                    language=language,
                    size_bytes=size_bytes,
                    total_lines=total,
                    code_lines=code,
                    blank_lines=blank,
                    comment_lines=comments,
                )
            )

    return results

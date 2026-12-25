"""Filesystem scanning, ignore filtering, language detection, and line counting."""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path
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
    if path.name == "Dockerfile":
        return "Dockerfile"
    if path.name == "Makefile":
        return "Makefile"
    return EXTENSION_MAP.get(path.suffix.lower(), "Unknown")


def should_ignore(relative_path: Path, config: dict[str, Any]) -> bool:
    """Return True if a relative path matches configured ignore rules."""
    ignore_dirs = set(config.get("ignore_dirs", []))
    ignore_exts = {ext.lower() for ext in config.get("ignore_extensions", [])}
    ignore_patterns = config.get("ignore_patterns", [])

    for part in relative_path.parts[:-1]:
        if part in ignore_dirs:
            return True

    if relative_path.suffix.lower() in ignore_exts:
        return True

    rel_str = str(relative_path)
    for pattern in ignore_patterns:
        if fnmatch.fnmatch(rel_str, pattern) or fnmatch.fnmatch(relative_path.name, pattern):
            return True

    return False


def count_lines(path: Path, language: str) -> tuple[int, int, int, int]:
    """Count total, code, blank, and comment lines for a source file."""
    prefixes = COMMENT_PREFIXES.get(language, ())
    total = 0
    blank = 0
    comments = 0
    code = 0

    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            total += 1
            if line == "\n" or line == "\r\n" or line == "":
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
    results: list[FileMetrics] = []

    for current_dir, dirs, files in os.walk(root, followlinks=True):
        dirs[:] = sorted(
            d for d in dirs if d not in ignore_dirs and not d.startswith(".")
        )

        current_path = Path(current_dir)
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

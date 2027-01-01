"""Static analysis utilities: language stats, TODO finder, duplicates, secrets, and health scoring."""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from repopulse.scanner import FileMetrics

TODO_PATTERN = re.compile(r"\b(TODO|FIXME|HACK)\b[:\s-]*(.*)", re.IGNORECASE)

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AWS Access Key", re.compile(r"\b(AKIA[0-9A-Z]{16})\b")),
    ("GitHub Token", re.compile(r"\b(ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{22,})\b")),
    ("Anthropic API Key", re.compile(r"\b(sk-ant-[A-Za-z0-9_-]{20,})\b")),
    (
        "Generic API Key",
        re.compile(
            r"""(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token)\s*[:=]\s*['"]([A-Za-z0-9_\-]{12,})['"]"""
        ),
    ),
    (
        "Private Key Header",
        re.compile(r"(-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"),
    ),
]


@dataclass(slots=True)
class TodoItem:
    """A TODO/FIXME/HACK annotation discovered in a file."""

    file: str
    line: int
    tag: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SecretFinding:
    """A potential hardcoded secret discovered during an audit."""

    file: str
    line: int
    rule: str
    preview: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DuplicateGroup:
    """Group of files sharing the same content digest."""

    digest: str
    size_bytes: int
    files: list[str]

    @property
    def wasted_bytes(self) -> int:
        """Bytes occupied by extra copies when one file is kept."""
        return self.size_bytes * max(0, len(self.files) - 1)

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "wasted_bytes": self.wasted_bytes}


@dataclass(slots=True)
class LanguageSummary:
    """Aggregated statistics for a single language."""

    language: str
    files: int
    total_lines: int
    code_lines: int
    blank_lines: int
    comment_lines: int
    size_bytes: int
    share_pct: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def mask_secret(value: str) -> str:
    """Redact the interior of a secret string while keeping boundary hints."""
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"


def compute_language_breakdown(files: list[FileMetrics]) -> tuple[list[LanguageSummary], dict[str, Any]]:
    """Aggregate per-language metrics and overall repository summary."""
    buckets: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "files": 0,
            "total_lines": 0,
            "code_lines": 0,
            "blank_lines": 0,
            "comment_lines": 0,
            "size_bytes": 0,
        }
    )

    total_lines = 0
    total_code = 0
    total_blank = 0
    total_comments = 0
    total_bytes = 0

    for item in files:
        bucket = buckets[item.language]
        bucket["files"] += 1
        bucket["total_lines"] += item.total_lines
        bucket["code_lines"] += item.code_lines
        bucket["blank_lines"] += item.blank_lines
        bucket["comment_lines"] += item.comment_lines
        bucket["size_bytes"] += item.size_bytes

        total_lines += item.total_lines
        total_code += item.code_lines
        total_blank += item.blank_lines
        total_comments += item.comment_lines
        total_bytes += item.size_bytes

    summaries: list[LanguageSummary] = []
    for language, stats in sorted(
        buckets.items(), key=lambda pair: pair[1]["code_lines"], reverse=True
    ):
        share = round((stats["total_lines"] / total_lines) * 100, 1) if total_lines else 0.0
        summaries.append(
            LanguageSummary(
                language=language,
                files=stats["files"],
                total_lines=stats["total_lines"],
                code_lines=stats["code_lines"],
                blank_lines=stats["blank_lines"],
                comment_lines=stats["comment_lines"],
                size_bytes=stats["size_bytes"],
                share_pct=share,
            )
        )

    totals = {
        "files": len(files),
        "total_lines": total_lines,
        "code_lines": total_code,
        "blank_lines": total_blank,
        "comment_lines": total_comments,
        "size_bytes": total_bytes,
        "avg_lines_per_file": round(total_lines / len(files), 1) if files else 0.0,
    }
    return summaries, totals


def find_todos(files: list[FileMetrics]) -> list[TodoItem]:
    """Scan files for TODO, FIXME, and HACK annotations."""
    findings: list[TodoItem] = []

    for item in files:
        try:
            content = item.path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for line_no, line in enumerate(content.splitlines(), start=1):
            match = TODO_PATTERN.search(line)
            if match:
                tag = match.group(1).upper()
                message = match.group(2).strip() or "(no description)"
                findings.append(
                    TodoItem(
                        file=item.relative_path.as_posix(),
                        line=line_no,
                        tag=tag,
                        message=message,
                    )
                )

    return findings


def find_large_files(files: list[FileMetrics], max_size_kb: int = 500) -> list[FileMetrics]:
    """Return files exceeding the configured size threshold in kilobytes."""
    threshold_bytes = max_size_kb * 1024
    oversized = [item for item in files if item.size_bytes > threshold_bytes]
    return sorted(oversized, key=lambda item: item.size_bytes, reverse=True)


def _quick_digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()


def find_duplicates(files: list[FileMetrics], *, include_empty: bool = False) -> list[DuplicateGroup]:
    """Identify groups of files that share identical content, skipping empty files by default."""
    by_digest: dict[str, list[FileMetrics]] = defaultdict(list)

    for item in files:
        if item.size_bytes == 0 and not include_empty:
            continue
        try:
            digest = _quick_digest(item.path)
        except OSError:
            continue
        by_digest[digest].append(item)

    groups: list[DuplicateGroup] = []
    for digest, group in by_digest.items():
        if len(group) > 1:
            groups.append(
                DuplicateGroup(
                    digest=digest[:12],
                    size_bytes=group[0].size_bytes,
                    files=sorted(member.relative_path.as_posix() for member in group),
                )
            )

    return sorted(groups, key=lambda g: g.size_bytes, reverse=True)


def scan_secrets(files: list[FileMetrics]) -> list[SecretFinding]:
    """Scan repository files for patterns resembling hardcoded credentials."""
    findings: list[SecretFinding] = []

    for item in files:
        try:
            content = item.path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for line_no, line in enumerate(content.splitlines(), start=1):
            for rule_name, pattern in SECRET_PATTERNS:
                match = pattern.search(line)
                if match:
                    matched_value = match.group(1)
                    findings.append(
                        SecretFinding(
                            file=item.relative_path.as_posix(),
                            line=line_no,
                            rule=rule_name,
                            preview=mask_secret(matched_value),
                        )
                    )

    return findings


def compute_health_score(
    *,
    todo_count: int,
    large_file_count: int,
    duplicate_group_count: int,
    secret_count: int,
) -> tuple[int, str]:
    """Compute a repository health score (0-100) and corresponding letter grade."""
    score = 100
    score -= todo_count * 2
    score -= large_file_count * 5
    score -= duplicate_group_count * 8
    score -= secret_count * 20

    if score >= 90:
        grade = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 60:
        grade = "D"
    else:
        grade = "F"

    return max(0, min(100, score)), grade

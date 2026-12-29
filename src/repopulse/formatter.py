"""Output formatting helpers for terminal tables, Markdown, CSV, JSON, and SARIF."""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Sequence
from urllib.parse import quote

from repopulse.analyzer import SecretFinding
from repopulse.scanner import FileMetrics


def format_bytes(size_bytes: int) -> str:
    """Format a byte count into a human-readable string.

    Raises:
        ValueError: If ``size_bytes`` is negative; a byte count cannot be
            below zero, so a negative value signals a caller bug rather
            than a size worth rendering.
    """
    if size_bytes < 0:
        raise ValueError(f"size_bytes must be non-negative, got {size_bytes}")
    units = ("B", "KB", "MB", "GB", "TB")
    value = float(size_bytes)
    unit_index = 0

    while value >=  1024 and unit_index < len(units) - 1:
        value /= 1024.0
        unit_index += 1

    if unit_index == 0:
        return f"{int(value)} B"
    return f"{value:.2f} {units[unit_index]}"


def format_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    """Render an aligned plain-text ASCII table."""
    str_headers = [str(h) for h in headers]
    str_rows = [[str(cell) for cell in row] for row in rows]

    widths = [len(h) for h in str_headers]
    for row in str_rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))

    def _render_line(cells: Sequence[str]) -> str:
        return " | ".join(cell.ljust(widths[idx]) for idx, cell in enumerate(cells))

    separator = "-+-".join("-" * w for w in widths)
    lines = [_render_line(str_headers), separator]
    lines.extend(_render_line(row) for row in str_rows)
    return "\n".join(lines)


def format_markdown_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    """Render a GitHub-Flavored Markdown table."""
    def escape_cell(value: Any) -> str:
        text = str(value).replace("|", r"\|")
        return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")

    header_line = "| " + " | ".join(map(escape_cell, headers)) + " |"
    divider_line = "| " + " | ".join("---" for _ in headers) + " |"
    body_lines = ["| " + " | ".join(map(escape_cell, row)) + " |" for row in rows]
    return "\n".join([header_line, divider_line, *body_lines])


def format_csv(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    """Render tabular data as CSV text."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(map(str, headers))
    writer.writerows(map(str, row) for row in rows)
    return output.getvalue().removesuffix("\n")


def format_json(payload: Any) -> str:
    """Serialize structured report output as pretty-printed JSON."""
    return json.dumps(payload, indent=2, ensure_ascii=False)


def format_sarif(secrets: Sequence[SecretFinding], large_files: Sequence[FileMetrics]) -> str:
    """Serialize audit findings as SARIF 2.1.0 without including matched source text."""
    rules = [
        {"id": "potential-secret", "shortDescription": {"text": "Potential hardcoded secret"}},
        {"id": "large-file", "shortDescription": {"text": "File exceeds the configured size limit"}},
    ]
    results = []

    def add_result(rule_id: str, message: str, path: str, line: int | None = None) -> None:
        location: dict[str, Any] = {"artifactLocation": {"uri": quote(path)}}
        if line is not None:
            location["region"] = {"startLine": line}
        results.append({
            "ruleId": rule_id,
            "level": "warning",
            "message": {"text": message},
            "locations": [{"physicalLocation": location}],
        })

    for secret in secrets:
        add_result("potential-secret", f"Potential secret: {secret.rule}", secret.file, secret.line)
    for file in large_files:
        add_result(
            "large-file",
            f"File size ({format_bytes(file.size_bytes)}) exceeds the configured limit.",
            file.relative_path.as_posix(),
        )

    run = {"tool": {"driver": {"name": "repopulse", "rules": rules}}, "results": results}
    return format_json({"version": "2.1.0", "runs": [run]})

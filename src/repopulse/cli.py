"""Command-line interface for RepoPulse."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from repopulse import __version__
from repopulse.analyzer import (
    compute_health_score,
    compute_language_breakdown,
    find_duplicates,
    find_large_files,
    find_todos,
    scan_secrets,
)
from repopulse.config import load_config
from repopulse.formatter import (
    format_bytes,
    format_csv,
    format_html_report,
    format_html_table,
    format_json,
    format_markdown_table,
    format_sarif,
    format_table,
    format_yaml,
)
from repopulse.git_info import get_git_info
from repopulse.organizer import execute_clean, find_cleanable_targets, group_by_extension
from repopulse.scanner import scan_repository

_STRUCTURED_FORMATS = {"json": format_json, "yaml": format_yaml}


def _emit(text: str, output_path: Path | None = None) -> None:
    if output_path is not None:
        output_path.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


def _render_tabular(
    fmt: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
    payload: object,
    *,
    title: str = "",
) -> str:
    if fmt == "html":
        return format_html_table(title, headers, rows)
    if fmt in _STRUCTURED_FORMATS:
        return _STRUCTURED_FORMATS[fmt](payload)
    if fmt == "markdown":
        return format_markdown_table(headers, rows)
    if fmt == "csv":
        return format_csv(headers, rows)
    return format_table(headers, rows)


def _cmd_config(args: argparse.Namespace) -> int:
    """Validate the selected configuration without scanning the repository."""
    path = Path(args.path)
    try:
        if path.is_dir():
            load_config(path, require_file=True)
        else:
            load_config(path.parent, path, require_file=True)
    except OSError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print("Configuration is valid.")
    return 0


def _cmd_scan(args: argparse.Namespace) -> int:
    root = Path(args.path)
    config = load_config(root, Path(args.config) if args.config else None)
    files = scan_repository(
        root,
        config,
        include_hidden=args.include_hidden,
        language_filter=args.lang,
    )
    summaries, totals = compute_language_breakdown(files)
    # The analyzer already orders by code lines. Keep that order for numeric ties.
    if args.sort == "name":
        summaries.sort(key=lambda item: item.language.casefold())
    elif args.sort == "files":
        summaries.sort(key=lambda item: item.files, reverse=True)
    elif args.sort == "total":
        summaries.sort(key=lambda item: item.total_lines, reverse=True)
    elif args.sort == "size":
        summaries.sort(key=lambda item: item.size_bytes, reverse=True)

    headers = ["Language", "Files", "Code", "Comments", "Blank", "Total", "Size", "Share %"]
    rows = [
        [
            item.language,
            item.files,
            item.code_lines,
            item.comment_lines,
            item.blank_lines,
            item.total_lines,
            format_bytes(item.size_bytes),
            f"{item.share_pct}%",
        ]
        for item in summaries
    ]

    if args.with_totals and args.format != "json":
        rows.append([
            "Total",
            totals["files"],
            totals["code_lines"],
            totals["comment_lines"],
            totals["blank_lines"],
            totals["total_lines"],
            format_bytes(totals["size_bytes"]),
            "100.0%" if totals["total_lines"] else "0.0%",
        ])

    payload = {
        "path": str(root.resolve()),
        "totals": totals,
        "languages": [s.to_dict() for s in summaries],
    }

    output = _render_tabular(args.format, headers, rows, payload, title="Language breakdown")
    if args.format == "html" or (args.format == "table" and not args.with_totals):
        summary = (
            f"Total: {totals['files']} files, {totals['code_lines']} code lines, "
            f"{format_bytes(totals['size_bytes'])} (avg {totals['avg_lines_per_file']} lines/file)"
        )
        if args.format == "html":
            output = format_html_report("RepoPulse scan", [output], summary)
        else:
            output += "\n\n" + summary
    _emit(output, Path(args.output) if args.output else None)
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    root = Path(args.path)
    config = load_config(root, Path(args.config) if args.config else None)
    files = scan_repository(root, config, include_hidden=args.include_hidden)

    max_size_kb = int(config["thresholds"]["max_file_size_kb"])
    min_score = int(config["thresholds"]["min_health_score"])

    todos = find_todos(files)
    large_files = find_large_files(files, max_size_kb=max_size_kb)
    duplicates = find_duplicates(files)
    secrets = scan_secrets(files)
    score, grade = compute_health_score(
        todo_count=len(todos),
        large_file_count=len(large_files),
        duplicate_group_count=len(duplicates),
        secret_count=len(secrets),
    )

    payload = {
        "path": str(root.resolve()),
        "health_score": score,
        "grade": grade,
        "summary": {
            "files_scanned": len(files),
            "todos": len(todos),
            "large_files": len(large_files),
            "duplicate_groups": len(duplicates),
            "potential_secrets": len(secrets),
        },
        "large_files": [
            {"file": f.relative_path.as_posix(), "size": format_bytes(f.size_bytes)}
            for f in large_files
        ],
        "duplicates": [d.to_dict() for d in duplicates],
        "secrets": [s.to_dict() for s in secrets],
    }

    if args.format == "sarif":
        _emit(format_sarif(secrets, large_files), Path(args.output) if args.output else None)
    elif args.format in _STRUCTURED_FORMATS:
        output = _STRUCTURED_FORMATS[args.format](payload)
        _emit(output, Path(args.output) if args.output else None)
    else:
        headers = ["Metric", "Count"]
        rows = [
            ["Files Scanned", len(files)],
            ["TODO / FIXME / HACK", len(todos)],
            [f"Large Files (> {max_size_kb} KB)", len(large_files)],
            ["Duplicate Groups", len(duplicates)],
            ["Potential Secrets", len(secrets)],
            ["Health Score", f"{score}/100 (Grade {grade})"],
        ]
        sections = [_render_tabular(args.format, headers, rows, payload, title="Health summary")]

        if secrets:
            secret_headers = ["File", "Line", "Rule", "Match"]
            secret_rows = [[s.file, s.line, s.rule, s.preview] for s in secrets]
            findings = _render_tabular(
                args.format, secret_headers, secret_rows, payload, title="Potential Secrets"
            )
            sections.append(findings if args.format == "html" else "\nPotential Secrets:\n" + findings)

        note = ""
        if args.strict and (secrets or score < min_score):
            note = (
                f"Strict audit failed: health score {score} (minimum {min_score}), "
                f"{len(secrets)} potential secret(s) detected."
            )

        if args.format == "html":
            output = format_html_report("RepoPulse audit", sections, note)
        else:
            if note:
                sections.append("\n" + note)
            output = "\n".join(sections)
        _emit(output, Path(args.output) if args.output else None)

    return 1 if args.strict and (secrets or score < min_score) else 0


def _cmd_todos(args: argparse.Namespace) -> int:
    root = Path(args.path)
    config = load_config(root, Path(args.config) if args.config else None)
    files = scan_repository(root, config, include_hidden=args.include_hidden)
    todos = find_todos(files)

    if args.count:
        counts = {"TODO": 0, "FIXME": 0, "HACK": 0}
        for todo in todos:
            counts[todo.tag] += 1
        counts["total"] = len(todos)
        headers = ["Tag", "Count"]
        rows = list(counts.items())
        payload = counts
    else:
        headers = ["File", "Line", "Tag", "Message"]
        rows = [[t.file, t.line, t.tag, t.message] for t in todos]
        payload = [t.to_dict() for t in todos]

    output = _render_tabular(args.format, headers, rows, payload)
    _emit(output, Path(args.output) if args.output else None)
    return 0


def _cmd_duplicates(args: argparse.Namespace) -> int:
    root = Path(args.path)
    config = load_config(root, Path(args.config) if args.config else None)
    files = scan_repository(root, config, include_hidden=args.include_hidden)
    groups = find_duplicates(files)

    headers = ["Digest", "Size", "Wasted", "Files"]
    rows = [
        [g.digest, format_bytes(g.size_bytes), format_bytes(g.wasted_bytes), "; ".join(g.files)]
        for g in groups
    ]
    payload = [g.to_dict() for g in groups]

    output = _render_tabular(args.format, headers, rows, payload)
    _emit(output, Path(args.output) if args.output else None)
    return 0


def _cmd_clean(args: argparse.Namespace) -> int:
    root = Path(args.path)
    config = load_config(root, Path(args.config) if args.config else None)
    candidates = find_cleanable_targets(root, config)
    if args.apply and candidates and not args.yes and sys.stdin.isatty():
        answer = input(f"Delete {len(candidates)} item(s)? [y/N] ").strip().lower()
        if answer not in ("y", "yes"):
            print("Aborted, nothing deleted.")
            return 0
    report = execute_clean(candidates, dry_run=not args.apply)

    headers = ["Path", "Type", "Size"]
    rows = [
        [c.relative_path, "directory" if c.is_dir else "file", format_bytes(c.size_bytes)]
        for c in candidates
    ]

    output = _render_tabular(args.format, headers, rows, report)
    if args.format == "table":
        mode = "Cleaned" if args.apply else "Dry-run (use --apply to remove)"
        output += (
            f"\n\n{mode}: {report['count']} item(s), "
            f"{format_bytes(report['reclaimed_bytes'])} reclaimable"
        )
    _emit(output, Path(args.output) if args.output else None)
    return 0


def _cmd_organize(args: argparse.Namespace) -> int:
    root = Path(args.path)
    config = load_config(root, Path(args.config) if args.config else None)
    files = scan_repository(root, config, include_hidden=args.include_hidden)
    groups = group_by_extension(files)

    headers = ["Extension", "Files", "Total Size"]
    rows = [[g["extension"], g["count"], format_bytes(g["size_bytes"])] for g in groups]

    output = _render_tabular(args.format, headers, rows, groups)
    _emit(output, Path(args.output) if args.output else None)
    return 0


def _cmd_git(args: argparse.Namespace) -> int:
    root = Path(args.path)
    info = get_git_info(root)
    if info is None:
        print(f"Not a Git repository: {root.resolve()}", file=sys.stderr)
        return 1

    headers = ["Field", "Value"]
    rows = [
        ["Branch", info.branch],
        ["Latest Commit", f"{info.latest_commit_hash} - {info.latest_commit_message}"],
        ["Commit Date", info.latest_commit_date],
        ["Staged Files", info.staged_files],
        ["Modified Files", info.modified_files],
        ["Untracked Files", info.untracked_files],
        ["Dirty Working Tree", "Yes" if info.is_dirty else "No"],
    ]

    output = _render_tabular(args.format, headers, rows, info.to_dict())
    _emit(output, Path(args.output) if args.output else None)
    return 0


def _add_common_options(parser: argparse.ArgumentParser, *, extra_formats: tuple[str, ...] = ()) -> None:
    parser.add_argument("path", nargs="?", default=".", help="Target repository directory (default: .)")
    parser.add_argument(
        "-f",
        "--format",
        choices=("table", "json", "yaml", "markdown", "csv", *extra_formats),
        default="table",
        help="Output format (default: table)",
    )
    parser.add_argument(
        "-c", "--config", help="Config file path (overrides REPOPULSE_CONFIG and local discovery)"
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Include hidden files and directories (starting with '.')",
    )
    parser.add_argument("-o", "--output", help="Write report to a file instead of stdout")


def build_parser() -> argparse.ArgumentParser:
    """Create and configure the root CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="repopulse",
        description="Inspect, audit, and organize local code repositories.",
    )

    parser.add_argument("-V", "--version", action="version", version=f"repopulse {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    config_parser = subparsers.add_parser("config", help="Check a configuration file")
    config_parser.add_argument("path", nargs="?", default=".", help="Config file or project directory (default: .)")
    config_parser.add_argument("--validate", action="store_true", required=True, help="Validate without scanning")
    config_parser.set_defaults(handler=_cmd_config)

    scan_parser = subparsers.add_parser("scan", help="Analyze languages and lines of code")
    _add_common_options(scan_parser, extra_formats=("html",))
    scan_parser.add_argument("--lang", help="Filter results by a single language name")
    scan_parser.add_argument(
        "--with-totals",
        action="store_true",
        help="Append a Total row to table, Markdown, or CSV output",
    )
    scan_parser.add_argument(
        "--sort",
        choices=("code", "files", "total", "size", "name"),
        default="code",
        help="Order languages by code lines (default), files, total lines, or bytes "
             "descending, or by name ascending",
    )
    scan_parser.set_defaults(handler=_cmd_scan)

    audit_parser = subparsers.add_parser("audit", help="Run repository health and security checks")
    _add_common_options(audit_parser, extra_formats=("sarif", "html"))
    audit_parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail with a non-zero exit code when critical issues are detected",
    )
    audit_parser.set_defaults(handler=_cmd_audit)

    todos_parser = subparsers.add_parser("todos", help="List TODO, FIXME, and HACK comments")
    _add_common_options(todos_parser)
    todos_parser.add_argument(
        "--count", action="store_true", help="Show counts per tag and a total instead of individual comments"
    )
    todos_parser.set_defaults(handler=_cmd_todos)

    dup_parser = subparsers.add_parser("duplicates", help="Detect duplicate files")
    _add_common_options(dup_parser)
    dup_parser.set_defaults(handler=_cmd_duplicates)

    clean_parser = subparsers.add_parser("clean", help="Find and remove cache/temporary artifacts")
    _add_common_options(clean_parser)
    clean_parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually delete matched targets (default is dry-run)",
    )
    clean_parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt when used with --apply",
    )
    clean_parser.set_defaults(handler=_cmd_clean)

    org_parser = subparsers.add_parser("organize", help="Group repository files by extension")
    _add_common_options(org_parser)
    org_parser.set_defaults(handler=_cmd_organize)

    git_parser = subparsers.add_parser("git", help="Show Git branch and working tree status")
    _add_common_options(git_parser)
    git_parser.set_defaults(handler=_cmd_git)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning a POSIX exit code."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        return int(args.handler(args))
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

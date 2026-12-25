"""Git repository metadata reader using the local git executable."""

from __future__ import annotations

import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class GitSummary:
    """High-level Git status and latest commit metadata."""

    branch: str
    latest_commit_hash: str
    latest_commit_message: str
    latest_commit_date: str
    staged_files: int
    modified_files: int
    untracked_files: int
    is_dirty: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )


def get_git_info(root: Path) -> GitSummary | None:
    """Collect branch, latest commit, and working tree status for a Git repo."""
    root = root.resolve()
    try:
        inside = _run_git(["rev-parse", "--is-inside-work-tree"], root)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

    if inside.stdout.strip().lower() != "true":
        return None

    branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], root).stdout.strip()

    if branch == "HEAD":

        try:

            branch = _run_git(["symbolic-ref", "--short", "HEAD"], root).stdout.strip() or branch

        except subprocess.CalledProcessError:

            pass
    try:
        log_out = _run_git(["log", "-1", "--format=%H|%s|%ai"], root).stdout.strip()
    except subprocess.CalledProcessError:
        log_out = ""
    commit_hash, commit_msg, commit_date = (log_out.split("|", 2) + ["", "", ""])[:3]

    status_out = _run_git(["status", "--porcelain"], root).stdout
    staged = 0
    modified = 0
    untracked = 0

    for line in status_out.splitlines():
        if len(line) < 2:
            continue
        index_status = line[0]
        worktree_status = line[1]
        if index_status == "?" and worktree_status == "?":
            untracked += 1
        else:
            if index_status != " ":
                staged += 1
            if worktree_status != " ":
                modified += 1

    return GitSummary(
        branch=branch,
        latest_commit_hash=commit_hash[:8],
        latest_commit_message=commit_msg,
        latest_commit_date=commit_date,
        staged_files=staged,
        modified_files=modified,
        untracked_files=untracked,
        is_dirty=(staged + modified + untracked) > 0,
    )

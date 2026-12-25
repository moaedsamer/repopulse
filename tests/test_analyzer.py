"""Baseline tests for repopulse.analyzer."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from repopulse.analyzer import (
    compute_health_score,
    compute_language_breakdown,
    find_duplicates,
    find_large_files,
    find_todos,
)
from repopulse.config import DEFAULT_CONFIG
from repopulse.scanner import scan_repository


class TestAnalyzer(unittest.TestCase):
    def test_language_breakdown_and_todos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "core.py").write_text(
                "# TODO: add caching\ndef run():\n    return 42\n",
                encoding="utf-8",
            )
            (root / "notes.md").write_text("# Notes\nLine two\n", encoding="utf-8")

            files = scan_repository(root, DEFAULT_CONFIG)
            summaries, totals = compute_language_breakdown(files)
            self.assertEqual(totals["files"], 2)
            self.assertEqual(totals["total_lines"], 5)
            self.assertEqual(summaries[0].language, "Python")

            todos = find_todos(files)
            self.assertEqual(len(todos), 1)
            self.assertEqual(todos[0].tag, "TODO")
            self.assertEqual(todos[0].message, "add caching")

    def test_find_duplicates_and_large_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("identical content\n", encoding="utf-8")
            (root / "b.txt").write_text("identical content\n", encoding="utf-8")
            (root / "big.txt").write_text("x" * 4096, encoding="utf-8")

            files = scan_repository(root, DEFAULT_CONFIG)
            groups = find_duplicates(files)
            self.assertEqual(len(groups), 1)
            self.assertEqual(groups[0].files, ["a.txt", "b.txt"])

            large = find_large_files(files, max_size_kb=2)
            self.assertEqual([f.relative_path.name for f in large], ["big.txt"])

    def test_compute_health_score_healthy_repo(self) -> None:
        score, grade = compute_health_score(
            todo_count=1,
            large_file_count=0,
            duplicate_group_count=0,
            secret_count=0,
        )
        self.assertEqual(score, 98)
        self.assertEqual(grade, "A")


if __name__ == "__main__":
    unittest.main()

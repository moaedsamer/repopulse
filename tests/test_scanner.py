"""Baseline tests for repopulse.scanner."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path, PurePosixPath, PureWindowsPath

from repopulse.config import DEFAULT_CONFIG
from repopulse.scanner import count_lines, detect_language, scan_repository, should_ignore


class TestScanner(unittest.TestCase):
    def test_detect_language_common_extensions(self) -> None:
        self.assertEqual(detect_language(Path("main.py")), "Python")
        self.assertEqual(detect_language(Path("app.ts")), "TypeScript")
        self.assertEqual(detect_language(Path("Dockerfile")), "Dockerfile")
        self.assertEqual(detect_language(Path("Makefile")), "Makefile")

    def test_count_lines_python_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.py"
            sample.write_text("# Header comment\nx = 1\n\ny = 2\n", encoding="utf-8")
            total, code, blank, comments = count_lines(sample, "Python")
            self.assertEqual((total, code, blank, comments), (4, 2, 1, 1))

    def test_count_lines_single_line_block_comment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.js"
            sample.write_text("/* one line */\nconst x = 1; /* trailing */\n", encoding="utf-8")
            self.assertEqual(count_lines(sample, "JavaScript"), (2, 1, 0, 1))

    def test_count_lines_multi_line_block_comment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "Main.java"
            sample.write_text(
                "/*\n interior\n still interior\n * starred\n */\nclass Main {}\n",
                encoding="utf-8",
            )
            self.assertEqual(count_lines(sample, "Java"), (6, 1, 0, 5))

    def test_count_lines_block_comment_ends_mid_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.css"
            sample.write_text(
                "/* header\n   continued */ .a { color: red; }\n.b { color: blue; }\n",
                encoding="utf-8",
            )
            self.assertEqual(count_lines(sample, "CSS"), (3, 2, 0, 1))

    def test_directory_and_nested_patterns_across_platforms(self) -> None:
        config = {"ignore_patterns": ["generated/", "docs/*.tmp", "logs/**/*.log", "*.min.js"]}
        for path_type in (PurePosixPath, PureWindowsPath):
            for name in ("generated/output.py", "generated/sub/file", "docs/draft.tmp",
                         "logs/2026/12/app.log", "logs/root.log", "src/app.min.js"):
                with self.subTest(path_type=path_type, name=name):
                    self.assertTrue(should_ignore(path_type(name), config))
            for name in ("generated", "generated-old/file", "src/draft.tmp", "logs/app.txt"):
                with self.subTest(path_type=path_type, name=name):
                    self.assertFalse(should_ignore(path_type(name), config))

    def test_scan_ignores_directory_trees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in ("generated/sub/output.py", "docs/draft.tmp", "docs/draft.md",
                         "src/cache-a/value.py", "tests/cache-a/value.py"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            config = {"ignore_patterns": ["generated/", "docs/*.tmp", "src/cache-*/"]}
            files = scan_repository(root, config)
            self.assertCountEqual([f.relative_path.as_posix() for f in files],
                                  ["docs/draft.md", "tests/cache-a/value.py"])

    def test_scan_repository_basic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("print('hello')\n", encoding="utf-8")
            (root / "README.md").write_text("# Title\n", encoding="utf-8")
            (root / "ignored.pyc").write_bytes(b"\x00\x01\x02")

            files = scan_repository(root, DEFAULT_CONFIG)
            rel_paths = [f.relative_path.as_posix() for f in files]
            self.assertEqual(rel_paths, ["README.md", "app.py"])


if __name__ == "__main__":
    unittest.main()

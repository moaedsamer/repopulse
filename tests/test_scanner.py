"""Baseline tests for repopulse.scanner."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from repopulse.config import DEFAULT_CONFIG
from repopulse.scanner import count_lines, detect_language, scan_repository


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

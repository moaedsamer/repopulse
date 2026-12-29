"""Baseline tests for repopulse.cli."""

from __future__ import annotations

import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from repopulse.cli import main


class TestCLI(unittest.TestCase):
    def test_scan_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "hello.py").write_text("x = 1\n", encoding="utf-8")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main(["scan", str(root), "--format", "json"])

            self.assertEqual(code, 0)
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload["totals"]["files"], 1)

    def test_scan_totals_row(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "hello.py").write_bytes(b"# a\nx=1\n\n")
            (root / "index.js").write_bytes(b"let x=1;\nx++;\n")
            expected = ["Total", "2", "3", "1", "1", "5", "23 B", "100.0%"]
            for fmt in ("table", "markdown", "csv"):
                with self.subTest(fmt=fmt), redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(["scan", tmp, "--format", fmt, "--with-totals"]), 0)
                    text = output.getvalue()
                    self.assertNotIn("Total:", text)
                    if fmt == "csv":
                        row = list(csv.reader(io.StringIO(text)))[-1]
                    else:
                        row = [cell.strip() for cell in text.splitlines()[-1].strip("|").split("|")]
                    self.assertEqual(row, expected)

    def test_scan_totals_with_no_matching_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as output:
            (Path(tmp) / "index.js").write_bytes(b"let x=1;\n")
            args = ["scan", tmp, "--lang", "Python", "--format", "csv", "--with-totals"]
            self.assertEqual(main(args), 0)
            rows = list(csv.reader(io.StringIO(output.getvalue())))
            self.assertEqual(rows[1:], [["Total", "0", "0", "0", "0", "0", "0 B", "0.0%"]])

    def test_scan_preserves_default_output_and_json_totals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "hello.py").write_bytes(b"x=1\n")

            def scan(fmt: str, *flags: str) -> str:
                with redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(["scan", tmp, "--format", fmt, *flags]), 0)
                return output.getvalue()

            self.assertIn("Total:", scan("table"))
            self.assertNotIn("Total,", scan("csv").splitlines()[-1])
            self.assertNotIn("| Total |", scan("markdown").splitlines()[-1])
            self.assertEqual(scan("json"), scan("json", "--with-totals"))

    def test_organize_table_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.js").write_text("console.log('ok');\n", encoding="utf-8")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main(["organize", str(root)])

            self.assertEqual(code, 0)
            self.assertIn(".js", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()

"""Baseline tests for repopulse.cli."""

from __future__ import annotations

import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from repopulse.cli import main


class TestCLI(unittest.TestCase):
    def test_config_validate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {"REPOPULSE_CONFIG": ""}):
            path = Path(tmp) / ".repopulse.json"
            path.write_text('{"thresholds": {"min_health_score": 75}}', encoding="utf-8")
            for target in (tmp, str(path)):
                with self.subTest(target=target), redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main(["config", target, "--validate"]), 0)
                    self.assertIn("valid", out.getvalue().lower())

    def test_config_validate_rejects_invalid_or_missing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.json"
            for content in (None, "{", '{"ignore_dirs": "vendor"}', '{"thresholds": {"max_file_size_kb": -1}}'):
                if content is not None:
                    path.write_text(content, encoding="utf-8")
                with self.subTest(content=content), redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(main(["config", str(path), "--validate"]), 1)
                    self.assertIn("Error:", err.getvalue())

    def test_config_validate_respects_environment_and_explicit_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.json"
            path.write_text("{}", encoding="utf-8")
            with mock.patch.dict("os.environ", {"REPOPULSE_CONFIG": str(path)}), redirect_stdout(io.StringIO()):
                self.assertEqual(main(["config", "--validate"]), 0)
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(main(["config", str(path.with_name("missing.json")), "--validate"]), 1)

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

    def test_scan_sort_orders_language_rows_without_changing_totals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("x=1\n" * 4, encoding="utf-8")
            (root / "b.go").write_text("// note\n" * 5 + "package main\n", encoding="utf-8")
            (root / "c.js").write_text("const data = '" + "x" * 1200 + "';\n", encoding="utf-8")
            (root / "d.js").write_text("const n = 1;\n", encoding="utf-8")

            def scan(*options: str) -> str:
                with redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(["scan", tmp, *options]), 0)
                return output.getvalue()

            default = json.loads(scan("--format", "json"))
            orders = {
                "code": ["Python", "JavaScript", "Go"],
                "files": ["JavaScript", "Python", "Go"],
                "total": ["Go", "Python", "JavaScript"],
                "size": ["JavaScript", "Go", "Python"],
                "name": ["Go", "JavaScript", "Python"],
            }
            for key, expected in orders.items():
                with self.subTest(sort=key):
                    payload = json.loads(scan("--format", "json", "--sort", key))
                    self.assertEqual([row["language"] for row in payload["languages"]], expected)
                    self.assertEqual(payload["totals"], default["totals"])
                    if key == "code":
                        self.assertEqual(payload, default)

            csv_output = scan("--format", "csv", "--sort", "size", "--with-totals")
            rows = list(csv.reader(io.StringIO(csv_output)))
            self.assertEqual([row[0] for row in rows[1:]], orders["size"] + ["Total"])

    def test_output_file_replaces_stdout_in_every_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            message = "café, résumé"
            (root / "hello.py").write_text(f"# TODO: {message}\n", encoding="utf-8")

            for fmt in ("table", "json", "markdown", "csv"):
                for flag in ("-o", "--output"):
                    with self.subTest(fmt=fmt, flag=flag):
                        output = Path(tmp) / f"report{flag}.{fmt}"
                        buffer = io.StringIO()
                        with redirect_stdout(buffer):
                            code = main(["todos", str(root), "--format", fmt, flag, str(output)])

                        self.assertEqual(code, 0)
                        self.assertEqual(buffer.getvalue(), "")
                        report = output.read_text(encoding="utf-8")
                        self.assertIn(message, report)
                        if fmt == "json":
                            self.assertEqual(json.loads(report), [
                                {"file": "hello.py", "line": 1, "tag": "TODO", "message": message}
                            ])
                        elif fmt == "csv":
                            self.assertEqual(list(csv.reader(io.StringIO(report))), [
                                ["File", "Line", "Tag", "Message"],
                                ["hello.py", "1", "TODO", message],
                            ])
                        elif fmt == "markdown":
                            self.assertIn(f"| hello.py | 1 | TODO | {message} |", report)
                        else:
                            self.assertIn("-+-", report)
                            self.assertIn("hello.py", report)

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

    def test_todos_lang_filter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "hello.py").write_text("# TODO: python task\n", encoding="utf-8")
            (root / "index.js").write_text("// TODO: js task\n", encoding="utf-8")

            def todos(*options: str) -> list[dict]:
                with redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(["todos", tmp, "--format", "json", *options]), 0)
                return json.loads(output.getvalue())

            self.assertEqual({row["file"] for row in todos()}, {"hello.py", "index.js"})
            filtered = todos("--lang", "Python")
            self.assertEqual([row["file"] for row in filtered], ["hello.py"])

    def test_organize_lang_filter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "hello.py").write_text("x = 1\n", encoding="utf-8")
            (root / "index.js").write_text("let x = 1;\n", encoding="utf-8")

            def organize(*options: str) -> list[dict]:
                with redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(["organize", tmp, "--format", "json", *options]), 0)
                return json.loads(output.getvalue())

            self.assertEqual(
                {row["extension"] for row in organize()}, {".py", ".js"}
            )
            filtered = organize("--lang", "Python")
            self.assertEqual([row["extension"] for row in filtered], [".py"])

    def test_keyboard_interrupt_returns_130(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stderr = io.StringIO()
            with (
                mock.patch(
                    "repopulse.cli.scan_repository",
                    side_effect=KeyboardInterrupt,
                ),
                redirect_stderr(stderr),
            ):
                code = main(["scan", tmp])

            self.assertEqual(code, 130)
            self.assertIn("Interrupted.", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

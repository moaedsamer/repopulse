import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from repopulse.analyzer import find_todos
from repopulse.cli import main
from repopulse.config import DEFAULT_CONFIG
from repopulse.scanner import scan_repository


class AnnotationTests(unittest.TestCase):
    def test_normalize_only_the_tag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "demo.py").write_text(
                "# todo: Fix Parser\n# Fixme: Timeout\n# hack - temporary\n# hacker\n",
                encoding="utf-8",
            )
            items = find_todos(scan_repository(root, DEFAULT_CONFIG))
            self.assertEqual(
                [(item.tag, item.message) for item in items],
                [("TODO", "Fix Parser"), ("FIXME", "Timeout"), ("HACK", "temporary")],
            )


class TodoCountTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_todos(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["todos", str(self.root), *args]), 0)
        return output.getvalue()

    def test_counts_across_files_and_formats(self):
        (self.root / "a.py").write_text("# todo: first\n# FIXME: later\n", encoding="utf-8")
        (self.root / "b.py").write_text("# TODO: second\n", encoding="utf-8")
        expected = {"TODO": 2, "FIXME": 1, "HACK": 0, "total": 3}
        self.assertEqual(json.loads(self.run_todos("--count", "-f", "json")), expected)
        self.assertEqual(
            self.run_todos("--count", "-f", "yaml").splitlines(),
            ['"TODO": 2', '"FIXME": 1', '"HACK": 0', '"total": 3'],
        )
        rows = list(csv.reader(io.StringIO(self.run_todos("--count", "-f", "csv"))))
        self.assertEqual(rows, [["Tag", "Count"]] + [[k, str(v)] for k, v in expected.items()])
        for fmt in ("table", "markdown"):
            with self.subTest(fmt=fmt):
                output = self.run_todos("--count", "-f", fmt)
                self.assertNotIn("a.py", output)
                for tag, count in expected.items():
                    self.assertRegex(output, rf"{tag}[ |]+{count}\b")

        details = json.loads(self.run_todos("-f", "json"))
        self.assertCountEqual([item["message"] for item in details], ["first", "later", "second"])

    def test_empty_scan_keeps_zero_counts(self):
        self.assertEqual(
            json.loads(self.run_todos("--count", "-f", "json")),
            {"TODO": 0, "FIXME": 0, "HACK": 0, "total": 0},
        )

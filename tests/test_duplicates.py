import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from repopulse.analyzer import DuplicateGroup, _quick_digest, find_duplicates
from repopulse.cli import main
from repopulse.config import DEFAULT_CONFIG
from repopulse.scanner import scan_repository


class WastedBytesTest(unittest.TestCase):
    def test_only_extra_copies_count_as_waste(self):
        for count, expected in [(2, 600), (3, 1200)]:
            with self.subTest(count=count):
                group = DuplicateGroup("abc", 600, [f"{i}.txt" for i in range(count)])
                self.assertEqual(group.wasted_bytes, expected)
                self.assertEqual(group.to_dict()["wasted_bytes"], expected)

    def test_duplicates_command_reports_bytes_and_formatted_sizes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("one.txt", "two.txt", "three.txt"):
                (Path(tmp) / name).write_bytes(b"x" * 600)

            for fmt in ("table", "markdown", "csv", "json", "yaml"):
                with self.subTest(fmt=fmt):
                    output = io.StringIO()
                    with redirect_stdout(output):
                        code = main(["duplicates", tmp, "--format", fmt])
                    self.assertEqual(code, 0)
                    text = output.getvalue()
                    if fmt == "json":
                        self.assertEqual(json.loads(text)[0]["wasted_bytes"], 1200)
                    elif fmt == "yaml":
                        self.assertIn('"wasted_bytes": 1200', text)
                    elif fmt == "csv":
                        row = next(csv.DictReader(io.StringIO(text)))
                        self.assertEqual(row["Size"], "600 B")
                        self.assertEqual(row["Wasted"], "1.17 KB")
                    else:
                        self.assertIn("Wasted", text)
                        self.assertIn("1.17 KB", text)


class EmptyFileDuplicatesTest(unittest.TestCase):
    def make_files(self, root):
        (root / "empty-a.txt").write_bytes(b"")
        (root / "empty-b.txt").write_bytes(b"")
        (root / "data-a.txt").write_bytes(b"abc")
        (root / "data-b.txt").write_bytes(b"abc")
        (root / "unique.txt").write_bytes(b"xyz")

    def assert_groups(self, groups, include_empty):
        expected = [(["data-a.txt", "data-b.txt"], 3, 3)]
        if include_empty:
            expected.append((["empty-a.txt", "empty-b.txt"], 0, 0))
        self.assertEqual(
            [(group["files"], group["size_bytes"], group["wasted_bytes"]) for group in groups],
            expected,
        )

    def test_find_duplicates_includes_empty_only_on_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_files(root)
            files = scan_repository(root, DEFAULT_CONFIG)
            self.assert_groups([group.to_dict() for group in find_duplicates(files)], False)
            self.assert_groups(
                [group.to_dict() for group in find_duplicates(files, include_empty=True)], True
            )

    def test_duplicates_command_includes_empty_only_on_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_files(Path(tmp))
            for include_empty in (False, True):
                with self.subTest(include_empty=include_empty):
                    args = [
                        "duplicates", tmp, "--format", "json",
                        "--config", str(Path(tmp) / "absent-config.json"),
                    ]
                    if include_empty:
                        args.append("--include-empty")
                    output = io.StringIO()
                    with redirect_stdout(output):
                        code = main(args)
                    self.assertEqual(code, 0)
                    self.assert_groups(json.loads(output.getvalue()), include_empty)

    def test_single_empty_file_does_not_form_a_duplicate_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "only-empty.txt").write_bytes(b"")
            files = scan_repository(root, DEFAULT_CONFIG)
            self.assertEqual(find_duplicates(files, include_empty=True), [])
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([
                    "duplicates", tmp, "--include-empty", "--format", "json",
                    "--config", str(root / "absent-config.json"),
                ])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue()), [])


class QuickDigestTest(unittest.TestCase):
    def test_files_sharing_a_long_header_have_different_digests(self):
        header = b"# Copyright (c) 2026 Example\n" * 20
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.py"
            second = Path(tmp) / "b.py"
            first.write_bytes(header + b"VALUE = 1\n")
            second.write_bytes(header + b"VALUE = 2\n")
            self.assertNotEqual(_quick_digest(first), _quick_digest(second))

    def test_identical_files_have_the_same_digest(self):
        content = b"x" * 20000
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.bin"
            second = Path(tmp) / "b.bin"
            first.write_bytes(content)
            second.write_bytes(content)
            self.assertEqual(_quick_digest(first), _quick_digest(second))


if __name__ == "__main__":
    unittest.main()

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from repopulse.cli import main
from repopulse.organizer import find_cleanable_targets


class CleanSizeTests(unittest.TestCase):
    def test_directory_size_includes_nested_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = root / "__pycache__"
            nested = cache / "sub"
            nested.mkdir(parents=True)
            (cache / "a.pyc").write_bytes(b"x" * 100)
            (nested / "b.pyc").write_bytes(b"y" * 250)
            targets = find_cleanable_targets(root, {"clean_targets": ["__pycache__", ".pytest_cache"]})
            self.assertEqual(len(targets), 1)
            self.assertEqual(targets[0].size_bytes, 350)

    def test_empty_directory_size_is_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".pytest_cache").mkdir()
            targets = find_cleanable_targets(root, {"clean_targets": ["__pycache__", ".pytest_cache"]})
            self.assertEqual(targets[0].size_bytes, 0)


class CleanReportTests(unittest.TestCase):
    def test_clean_json_targets_have_exact_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = root / "__pycache__"
            cache.mkdir()
            (cache / "module.pyc").write_bytes(b"abc")
            (root / ".coverage").write_bytes(b"data")

            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["clean", str(root), "--format", "json"])

            self.assertEqual(code, 0)
            self.assertCountEqual(
                json.loads(output.getvalue())["targets"],
                [
                    {"path": "__pycache__", "type": "directory", "size_bytes": 3},
                    {"path": ".coverage", "type": "file", "size_bytes": 4},
                ],
            )


if __name__ == "__main__":
    unittest.main()

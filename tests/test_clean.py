import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()

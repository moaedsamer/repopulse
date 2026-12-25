import tempfile
import unittest
from pathlib import Path

from repopulse.analyzer import _quick_digest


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

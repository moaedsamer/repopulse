import tempfile
import unittest
from pathlib import Path

from repopulse.scanner import count_lines


class BlankLineTests(unittest.TestCase):
    def test_whitespace_and_mixed_line_endings(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.py"
            path.write_bytes(b"x = 1\n   \n\t\r\n  # note\r\ny = 2\n  ")
            self.assertEqual(count_lines(path, "Python"), (6, 2, 3, 1))

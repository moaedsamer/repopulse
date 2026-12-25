import tempfile
import unittest
from pathlib import Path

from repopulse.config import load_config
from repopulse.scanner import scan_repository


class ScannerSymlinkTests(unittest.TestCase):
    def test_circular_symlink_terminates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            try:
                (root / "loop").symlink_to(root, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks not available")
            files = scan_repository(root, load_config(root))
            self.assertEqual([f.relative_path.as_posix() for f in files], ["main.py"])


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path

from repopulse.config import load_config
from repopulse.scanner import scan_repository


class ScannerBinaryTests(unittest.TestCase):
    def test_scan_tolerates_binary_and_latin1_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "logo.py").write_bytes(b"\x89PNG\r\n\x1a\n\x00\xff\xfe binary\n")
            (root / "latin.py").write_bytes("# caf\xe9\nx = 1\n".encode("latin-1"))
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            files = scan_repository(root, load_config(root))
            self.assertEqual({f.relative_path.as_posix() for f in files}, {"logo.py", "latin.py", "main.py"})


if __name__ == "__main__":
    unittest.main()

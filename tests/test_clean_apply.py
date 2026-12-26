import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from repopulse.cli import main


class CleanApplyTests(unittest.TestCase):
    def test_apply_removes_nonempty_cache_and_dry_run_keeps_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = root / "__pycache__"
            cache.mkdir()
            (cache / "app.cpython-312.pyc").write_bytes(b"bytecode")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["clean", str(root)]), 0)
            self.assertTrue(cache.exists())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["clean", str(root), "--apply"]), 0)
            self.assertFalse(cache.exists())


if __name__ == "__main__":
    unittest.main()

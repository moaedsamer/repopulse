import contextlib
import io
import tempfile
import unittest
from unittest import mock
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



class CleanPromptTests(unittest.TestCase):
    def _make_cache(self, root):
        cache = root / "__pycache__"
        cache.mkdir()
        (cache / "app.cpython-312.pyc").write_bytes(b"bytecode")
        return cache

    def test_prompt_decline_keeps_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = self._make_cache(root)
            with mock.patch("sys.stdin.isatty", return_value=True), mock.patch(
                "builtins.input", return_value="n"
            ), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["clean", str(root), "--apply"]), 0)
            self.assertTrue(cache.exists())

    def test_prompt_accept_deletes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = self._make_cache(root)
            with mock.patch("sys.stdin.isatty", return_value=True), mock.patch(
                "builtins.input", return_value="y"
            ), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["clean", str(root), "--apply"]), 0)
            self.assertFalse(cache.exists())

    def test_yes_skips_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = self._make_cache(root)
            with mock.patch("sys.stdin.isatty", return_value=True), mock.patch(
                "builtins.input", side_effect=AssertionError("prompt shown")
            ), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["clean", str(root), "--apply", "--yes"]), 0)
            self.assertFalse(cache.exists())


if __name__ == "__main__":
    unittest.main()

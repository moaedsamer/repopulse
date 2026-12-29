"""Baseline tests for repopulse.cli."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from repopulse.cli import main


class TestCLI(unittest.TestCase):
    def test_scan_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "hello.py").write_text("x = 1\n", encoding="utf-8")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main(["scan", str(root), "--format", "json"])

            self.assertEqual(code, 0)
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload["totals"]["files"], 1)

    def test_organize_table_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.js").write_text("console.log('ok');\n", encoding="utf-8")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main(["organize", str(root)])

            self.assertEqual(code, 0)
            self.assertIn(".js", buffer.getvalue())

    def test_keyboard_interrupt_returns_130(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stderr = io.StringIO()
            with (
                mock.patch(
                    "repopulse.cli.scan_repository",
                    side_effect=KeyboardInterrupt,
                ),
                redirect_stderr(stderr),
            ):
                code = main(["scan", tmp])

            self.assertEqual(code, 130)
            self.assertIn("Interrupted.", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

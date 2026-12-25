import tempfile
import unittest
from pathlib import Path

import io
import json
from contextlib import redirect_stdout

from repopulse.cli import main


class EmptyScanTests(unittest.TestCase):
    def test_empty_zero_byte_and_filtered_scans(self):
        with tempfile.TemporaryDirectory() as tmp:
            for create, args, count in [(False, [], 0), (True, [], 1), (True, ["--lang", "Rust"], 0)]:
                with self.subTest(create=create, args=args):
                    if create:
                        (Path(tmp) / "empty.py").touch()
                    output = io.StringIO()
                    with redirect_stdout(output):
                        code = main(["scan", tmp, "--format", "json", *args])
                    self.assertEqual(code, 0)
                    report = json.loads(output.getvalue())
                    self.assertEqual(report["totals"]["files"], count)
                    self.assertEqual(report["totals"]["avg_lines_per_file"], 0.0)
                    self.assertEqual([row["share_pct"] for row in report["languages"]], [0.0] * count)

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from repopulse.cli import main


class AuditStrictTests(unittest.TestCase):
    def run_audit(self, root, *extra):
        with contextlib.redirect_stdout(io.StringIO()):
            return main(["audit", str(root), *extra])

    def test_strict_below_min_score_exits_one_text_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            (root / ".repopulse.json").write_text(json.dumps({"thresholds": {"min_health_score": 101}}), encoding="utf-8")
            self.assertEqual(self.run_audit(root, "--strict"), 1)
            self.assertEqual(self.run_audit(root, "--strict", "--format", "json"), 1)
            self.assertEqual(self.run_audit(root), 0)

    def test_strict_passing_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            (root / ".repopulse.json").write_text(json.dumps({"thresholds": {"min_health_score": 0}}), encoding="utf-8")
            self.assertEqual(self.run_audit(root, "--strict"), 0)


if __name__ == "__main__":
    unittest.main()

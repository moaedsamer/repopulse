import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from repopulse.cli import main

FAKE_SECRET = "supersecretvalue123"


class SecretRedactionTests(unittest.TestCase):
    def test_audit_output_never_echoes_raw_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text(f'api_key = "{FAKE_SECRET}"\n', encoding="utf-8")
            for fmt in ("table", "markdown", "csv", "json"):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    main(["audit", str(root), "--format", fmt])
                self.assertNotIn(FAKE_SECRET, out.getvalue(), fmt)


if __name__ == "__main__":
    unittest.main()

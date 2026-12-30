import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from repopulse.analyzer import SECRET_PATTERNS, mask_secret
from repopulse.cli import main

FAKE_SECRET = "supersecretvalue123"
# Clearly fake example only — not a real Anthropic key.
FAKE_ANTHROPIC_KEY = "sk-ant-" + "FAKEexample1234567890"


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

    def test_anthropic_key_detected_and_masked(self):
        pattern = dict(SECRET_PATTERNS)["Anthropic API Key"]
        match = pattern.search(f'key = "{FAKE_ANTHROPIC_KEY}"')
        self.assertIsNotNone(match)
        masked = mask_secret(match.group(1))
        self.assertNotIn(FAKE_ANTHROPIC_KEY, masked)
        self.assertTrue(masked.startswith("sk-a"))
        self.assertIn("*", masked)

    def test_short_anthropic_like_value_not_detected(self):
        pattern = dict(SECRET_PATTERNS)["Anthropic API Key"]
        self.assertIsNone(pattern.search("sk-ant-short"))
        self.assertIsNone(pattern.search("sk-ant-" + "x" * 19))


if __name__ == "__main__":
    unittest.main()

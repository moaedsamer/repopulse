import unittest
from pathlib import Path

from repopulse.scanner import detect_language


class ExtensionTests(unittest.TestCase):
    def test_mixed_case_extensions(self):
        for name, language in [("README.MD", "Markdown"), ("SCRIPT.PY", "Python"),
                               ("CONFIG.Json", "JSON"), ("other.XYZ", "Unknown")]:
            with self.subTest(name=name):
                self.assertEqual(detect_language(Path(name)), language)

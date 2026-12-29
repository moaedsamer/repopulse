import unittest
from pathlib import Path

from repopulse.scanner import detect_language


class ExtensionTests(unittest.TestCase):
    def test_mixed_case_extensions(self):
        for name, language in [("README.MD", "Markdown"), ("SCRIPT.PY", "Python"),
                               ("CONFIG.Json", "JSON"), ("other.XYZ", "Unknown")]:
            with self.subTest(name=name):
                self.assertEqual(detect_language(Path(name)), language)

    def test_dockerfile_filenames(self):
        for name in ["Dockerfile", "Dockerfile.dev", "Dockerfile.prod",
                     "app.dockerfile", "APP.DOCKERFILE", "dockerfile"]:
            with self.subTest(name=name):
                self.assertEqual(detect_language(Path(name)), "Dockerfile")

    def test_dockerfile_lookalikes_are_not_dockerfiles(self):
        for name, language in [("Dockerfilex", "Unknown"),
                               ("myDockerfile", "Unknown"),
                               ("notes.dockerfile.md", "Markdown")]:
            with self.subTest(name=name):
                self.assertEqual(detect_language(Path(name)), language)

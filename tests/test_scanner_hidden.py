import tempfile
import unittest
from pathlib import Path

from repopulse.config import load_config
from repopulse.scanner import scan_repository


class ScannerHiddenTests(unittest.TestCase):
    def make_tree(self, root):
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
        (root / ".git").mkdir()
        (root / ".git" / "config").write_text("[core]\n", encoding="utf-8")
        (root / "main.py").write_text("x = 1\n", encoding="utf-8")

    def paths(self, files):
        return {f.relative_path.as_posix() for f in files}

    def test_include_hidden_traverses_hidden_dirs_but_not_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_tree(root)
            files = scan_repository(root, load_config(root), include_hidden=True)
            paths = self.paths(files)
            self.assertIn(".github/workflows/ci.yml", paths)
            self.assertNotIn(".git/config", paths)

    def test_default_skips_hidden_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_tree(root)
            files = scan_repository(root, load_config(root))
            self.assertNotIn(".github/workflows/ci.yml", self.paths(files))


if __name__ == "__main__":
    unittest.main()

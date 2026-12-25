import tempfile
import unittest
from pathlib import Path

from repopulse.analyzer import find_todos
from repopulse.config import DEFAULT_CONFIG
from repopulse.scanner import scan_repository


class AnnotationTests(unittest.TestCase):
    def test_normalize_only_the_tag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "demo.py").write_text(
                "# todo: Fix Parser\n# Fixme: Timeout\n# hack - temporary\n# hacker\n",
                encoding="utf-8",
            )
            items = find_todos(scan_repository(root, DEFAULT_CONFIG))
            self.assertEqual(
                [(item.tag, item.message) for item in items],
                [("TODO", "Fix Parser"), ("FIXME", "Timeout"), ("HACK", "temporary")],
            )

import tempfile
import unittest
from pathlib import Path

from copy import deepcopy

from repopulse.config import DEFAULT_CONFIG, load_config


class ConfigTests(unittest.TestCase):
    def test_project_overrides_stay_local(self):
        defaults = deepcopy(DEFAULT_CONFIG)
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            (Path(first) / ".repopulse.json").write_text(
                '{"ignore_dirs":["private"],"thresholds":{"max_file_size_kb":12}}',
                encoding="utf-8",
            )
            config = load_config(Path(first))
            self.assertIn("private", config["ignore_dirs"])
            self.assertEqual(config["thresholds"]["max_file_size_kb"], 12)
            self.assertEqual(load_config(Path(second)), defaults)
            self.assertEqual(DEFAULT_CONFIG, defaults)

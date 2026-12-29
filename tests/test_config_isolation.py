import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_config_path_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local = root / ".repopulse.json"
            shared = root / "team settings.json"
            explicit = root / "explicit.json"
            local.write_text('{"thresholds":{"min_health_score":60}}', encoding="utf-8")
            shared.write_text('{"thresholds":{"min_health_score":80}}', encoding="utf-8")
            explicit.write_text('{"thresholds":{"min_health_score":90}}', encoding="utf-8")

            with patch.dict(os.environ, REPOPULSE_CONFIG=str(shared)):
                self.assertEqual(load_config(root, explicit)["thresholds"]["min_health_score"], 90)
                self.assertEqual(load_config(root)["thresholds"]["min_health_score"], 80)
            with patch.dict(os.environ, REPOPULSE_CONFIG=""):
                self.assertEqual(load_config(root)["thresholds"]["min_health_score"], 60)

import json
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

    def test_invalid_config_identifies_field(self):
        cases = [
            ({"ingore_dirs": []}, "ingore_dirs"),
            ({"ignore_dirs": "tmp"}, "ignore_dirs"),
            ({"ignore_extensions": None}, "ignore_extensions"),
            ({"ignore_patterns": {}}, "ignore_patterns"),
            ({"clean_targets": False}, "clean_targets"),
            ({"thresholds": []}, "thresholds"),
        ]
        for value in ("big", None, -1, True, False, float("nan"), float("inf"), -float("inf")):
            data = {"thresholds": {"max_file_size_kb": value}}
            cases.append((data, r"thresholds\.max_file_size_kb"))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / ".repopulse.json"
            for data, field in cases:
                with self.subTest(data=data):
                    path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, field):
                        load_config(root, path)

    def test_valid_thresholds_from_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "shared.json"
            thresholds = {"max_file_size_kb": 0, "min_health_score": 72.5}
            path.write_text(json.dumps({"thresholds": thresholds}), encoding="utf-8")
            with patch.dict(os.environ, REPOPULSE_CONFIG=str(path)):
                self.assertEqual(load_config(root)["thresholds"], thresholds)

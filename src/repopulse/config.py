"""Configuration loading and default settings for RepoPulse."""

from __future__ import annotations

import json
import math
import os
from copy import deepcopy
from pathlib import Path
from typing import Any

CONFIG_FILENAMES = (".repopulse.json", "repopulse.config.json")

DEFAULT_CONFIG: dict[str, Any] = {
    "ignore_dirs": [
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "env",
        "dist",
        "build",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        "target",
    ],
    "ignore_extensions": [
        ".pyc",
        ".pyo",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".ico",
        ".webp",
        ".pdf",
        ".zip",
        ".tar",
        ".gz",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".woff",
        ".woff2",
    ],
    "ignore_patterns": [
        "*.min.js",
        "*.min.css",
        "package-lock.json",
    ],
    "clean_targets": [
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".coverage",
        "*.egg-info",
    ],
    "thresholds": {
        "max_file_size_kb": 500,
        "min_health_score": 70,
    },
}


def find_config_file(root: Path) -> Path | None:
    """Locate a RepoPulse configuration file inside the target directory."""
    for name in CONFIG_FILENAMES:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return None


def load_config(root: Path, explicit_path: Path | None = None) -> dict[str, Any]:
    """Load and validate configuration from disk and merge it with defaults."""
    config = deepcopy(DEFAULT_CONFIG)
    config_file = explicit_path
    if config_file is None:
        env_path = os.environ.get("REPOPULSE_CONFIG")
        config_file = Path(env_path) if env_path else find_config_file(root)
    if config_file is None or not config_file.exists():
        return config

    with config_file.open("r", encoding="utf-8") as handle:
        user_data = json.load(handle)

    if not isinstance(user_data, dict):
        raise ValueError(f"Configuration file {config_file} must contain a JSON object.")

    for key, value in user_data.items():
        if key not in DEFAULT_CONFIG:
            raise ValueError(f"Unknown configuration key {key!r}.")

        if key == "thresholds":
            if not isinstance(value, dict):
                raise ValueError("thresholds must be a JSON object.")
            for name, number in value.items():
                if (
                    isinstance(number, bool)
                    or not isinstance(number, (int, float))
                    or number < 0
                    or (isinstance(number, float) and not math.isfinite(number))
                ):
                    raise ValueError(f"thresholds.{name} must be a finite, non-negative number.")
            config[key].update(value)
        else:
            if not isinstance(value, list):
                raise ValueError(f"{key} must be a list.")
            for item in value:
                if item not in config[key]:
                    config[key].append(item)

    return config

"""Configuration loading and default settings for RepoPulse."""

from __future__ import annotations

import json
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
    """Load configuration from disk and merge it with defaults."""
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

    for list_key in ("ignore_dirs", "ignore_extensions", "ignore_patterns", "clean_targets"):
        if list_key in user_data and isinstance(user_data[list_key], list):
            for item in user_data[list_key]:
                if item not in config[list_key]:
                    config[list_key].append(item)

    if "thresholds" in user_data and isinstance(user_data["thresholds"], dict):
        config["thresholds"].update(user_data["thresholds"])

    return config

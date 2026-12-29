# RepoPulse

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Contributions Welcome](https://img.shields.io/badge/contributions-welcome-brightgreen.svg)](CONTRIBUTING.md)

**RepoPulse** is a lightweight, zero-dependency Python CLI tool for inspecting, auditing, and organizing local code repositories.

> **Open-Source Contribution Challenge:**
> This repository intentionally contains **20 real-world bugs and edge-case defects** tracked in the [Issues tab](https://github.com/moaedsamer/repopulse/issues) — ranging from beginner-friendly `good first issue` tickets to tricky edge cases. No inline hints are left in the code: reproduce the bug, hunt down the root cause, write a regression test, and open a Pull Request!

## Features

- **`repopulse scan`** — Language breakdown, code/comment/blank line statistics, and size metrics.
- **`repopulse audit`** — Repository health score, oversized file detection, duplicate detection, and credential scanning.
- **`repopulse todos`** — Extracts `TODO`, `FIXME`, and `HACK` annotations across the codebase.
- **`repopulse duplicates`** — Finds duplicate files across directories.
- **`repopulse clean`** — Dry-run and cleanup of cache/temporary artifacts (`__pycache__`, `.pytest_cache`, etc.).
- **`repopulse organize`** — Summarizes files grouped by extension and total size.
- **`repopulse git`** — Displays current branch, latest commit, and working tree status.
- **Multiple Output Formats** — Render reports as `table`, `json`, `markdown`, or `csv`.

## Quick Start

### Install in editable mode

```bash
git clone https://github.com/moaedsamer/repopulse.git
cd repopulse
pip install -e .
```

Or run directly without installing:

```bash
PYTHONPATH=src python -m repopulse scan .
```

### Usage Examples

```bash
# Check installed version
repopulse --version

# Scan the current repository
repopulse scan .

# Export a Markdown language summary
repopulse scan . --format markdown

# Run a repository health & security audit
repopulse audit . --strict

# List TODO/FIXME comments as CSV
repopulse todos . --format csv

# Preview cleanable cache folders (dry-run by default)
repopulse clean .

# Inspect Git status summary
repopulse git .
```

## Configuration

Add a `.repopulse.json` file to your project root to customize ignore rules and audit thresholds:

```json
{
  "ignore_dirs": ["vendor", "coverage"],
  "ignore_patterns": ["docs/*.tmp", "build/"],
  "thresholds": {
    "max_file_size_kb": 500,
    "min_health_score": 75
  }
}
```

To share a configuration across repositories, set `REPOPULSE_CONFIG` to the path of a JSON file.
An explicit `-c` or `--config` takes precedence. Without that flag, an unset or empty variable
leaves RepoPulse to look for `.repopulse.json` and then `repopulse.config.json` in the target directory.

Use `/` in patterns on every platform. A trailing slash such as `build/` skips matching directories and their contents. A `**` component matches zero or more directories, so `logs/**/*.log` covers both `logs/app.log` and `logs/archive/app.log`.

## Running Tests

RepoPulse uses Python's built-in `unittest` framework (zero external test dependencies required):

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Contributing

We love pull requests! Pick an open issue from the [Issues page](https://github.com/moaedsamer/repopulse/issues), comment to claim it, and read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting your PR.

## License

MIT License — see [LICENSE](LICENSE) for details.

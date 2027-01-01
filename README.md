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
- **`repopulse duplicates`** finds identical files across directories. `Size` is the size of one file. `Wasted` counts the bytes in all extra copies (`wasted_bytes` in JSON and YAML).
- **`repopulse clean`** — Dry-run and cleanup of cache/temporary artifacts (`__pycache__`, `.pytest_cache`, etc.).
- **`repopulse organize`** — Summarizes files grouped by extension and total size.
- **`repopulse git`** — Displays current branch, latest commit, and working tree status.
- **Multiple Output Formats** — Render reports as `table`, `json`, `yaml`, `markdown`, or `csv`. The `scan` and `audit` commands also support standalone HTML (and `audit` supports SARIF).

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

# Save self-contained reports to open offline in a browser
repopulse scan . --format html -o ../languages.html
repopulse audit . --format html -o ../audit.html

# Save the full scan report as YAML
repopulse scan . --format yaml --output scan.yaml

# Include a final Total row in a CSV export
repopulse scan . --format csv --with-totals

# Run a repository health & security audit
repopulse audit . --strict

# Export potential secrets and large files for GitHub code scanning
repopulse audit . --format sarif --output audit.sarif

# List TODO/FIXME comments as CSV
repopulse todos . --format csv
repopulse todos . --count --format json

# Preview cleanable cache folders (dry-run by default)
repopulse clean .

# Inspect Git status summary
repopulse git .
```

Use `repopulse scan . --sort size` to show the largest languages by byte count
first. Numeric sorts (`code` by default, `files`, `total` for all lines, or
`size`) run highest first. Use `--sort name` for alphabetical order.

Use `scan --with-totals` to append a **Total** row in CSV, Markdown, or table
output. In a table the row replaces the usual summary below the table. JSON
always includes its own `totals` object.

## CLI Reference

Every subcommand takes an optional `path` (default: `.`, the current directory)
and the common flags below. Run `repopulse <command> --help` for the exact
flags of one command, or `repopulse --version` (`-V`) for the version.

| Command | What it does | Extra flags |
| --- | --- | --- |
| `scan` | Language breakdown with code/comment/blank line counts and sizes | `--lang LANG` — only this language; `--sort` — order languages |
| `audit` | Health score, oversized files, duplicates, TODO count, potential secrets | `--strict` — see exit codes below |
| `todos` | Lists `TODO`, `FIXME` and `HACK` comments with file and line | `--count` shows counts for each tag (including zeros) and a total instead |
| `duplicates` | Groups files with identical content | — |
| `clean` | Lists cache/temporary artifacts; dry-run unless told otherwise | `--apply` — actually delete the listed targets |
| `organize` | Groups files by extension with counts and total size | — |
| `git` | Branch, latest commit, and staged/modified/untracked counts | — |

Common flags (all subcommands):

| Flag | Meaning |
| --- | --- |
| `-f`, `--format {table,json,markdown,csv}` | Output format (default: `table`) |
| `-c`, `--config CONFIG` | Use this config file instead of looking for `.repopulse.json` in `path` |
| `--include-hidden` | Include hidden files and directories (names starting with `.`) |
| `-o`, `--output OUTPUT` | Write the report to this file instead of stdout |

### Exit codes

| Code | When |
| --- | --- |
| `0` | The command ran. For `audit --strict`, the health score met `thresholds.min_health_score` and no potential secrets were found. |
| `1` | `audit --strict` failed (score below `min_health_score`, or at least one potential secret); `git` was pointed at a directory that is not a Git repository; or the path/config could not be read (missing path, invalid config JSON, config that is not a JSON object). |
| `2` | Invalid command line (unknown command or flag, bad `--format` value) — standard `argparse` behaviour. |

Without `--strict`, `audit` always exits `0` when it runs, even if it reports
secrets or a low score, so use `--strict` in CI:

```bash
repopulse audit . --strict || echo "audit gate failed"
```

## Configuration

To validate configuration without scanning files, run `repopulse config --validate`
from the project root. You can also pass a directory or a specific JSON file,
for example `repopulse config ci/settings.json --validate`. An explicit file
takes precedence over `REPOPULSE_CONFIG`. For a directory, the usual environment
and local discovery rules apply. The command exits with 0 for a valid file and
1 for a missing, unreadable or invalid file. Other commands can still use defaults
when no configuration file is present.

Add a `.repopulse.json` file to your project root to customize ignore rules and audit thresholds:

A complete example using every supported key:

```json
{
  "ignore_dirs": ["vendor", "coverage"],
  "ignore_extensions": [".log", ".tmp"],
  "ignore_patterns": ["docs/*.tmp", "build/"],
  "clean_targets": ["htmlcov", ".cache"],
  "thresholds": {
    "max_file_size_kb": 500,
    "min_health_score": 75
  }
}
```

| Key | Used by | Default (when omitted) |
| --- | --- | --- |
| `ignore_dirs` | every scanning command | `.git`, `__pycache__`, `node_modules`, `.venv`, `venv`, `env`, `dist`, `build`, `.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `.tox`, `target` |
| `ignore_extensions` | every scanning command | `.pyc`, `.pyo`, common image/archive/binary/font extensions (`.png`, `.jpg`, `.zip`, `.exe`, `.woff2`, …) |
| `ignore_patterns` | every scanning command | `*.min.js`, `*.min.css`, `package-lock.json` |
| `clean_targets` | `clean` | `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.coverage`, `*.egg-info` |
| `thresholds.max_file_size_kb` | `audit` (large-file list) | `500` |
| `thresholds.min_health_score` | `audit --strict` | `70` |

How merging works: the four list keys are **added to** the defaults above
(duplicates are skipped), so listing `"vendor"` does not stop `node_modules`
from being ignored. `thresholds` values **replace** the defaults one key at a
time, so you can set only `min_health_score` and keep the default
`max_file_size_kb`. Unknown keys are ignored.

RepoPulse looks for `.repopulse.json` first, then `repopulse.config.json`, in
the target directory. Pass `-c/--config` to use a file somewhere else.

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

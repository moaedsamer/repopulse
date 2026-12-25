# Contributing to RepoPulse

Thank you for your interest in contributing to **RepoPulse**!

## How to Contribute

1. Browse the [open issues](https://github.com/moaedsamer/repopulse/issues) and pick one that matches your skill level:
   - **`good first issue`** — Great starting points for first-time contributors.
   - **`difficulty: medium`** — Deeper bugs involving file I/O, config handling, security, or analysis logic.
   - **`difficulty: hard`** — Edge cases involving OS paths, symlinks, Git plumbing, or error resilience.
2. Leave a short comment on the issue so others know you are working on it.
3. Fork the repository and create a feature/fix branch:
   ```bash
   git checkout -b fix/issue-12-short-description
   ```
4. Reproduce the issue locally and write a **failing unit test** first.
5. Implement a clean, focused fix in `src/repopulse/`.
6. Verify the full test suite passes:
   ```bash
   PYTHONPATH=src python -m unittest discover -s tests -v
   ```
7. Commit your changes with a clear message and open a Pull Request referencing the issue (`Fixes #<number>`).

## Guidelines

- Keep RepoPulse **zero-dependency** (Python 3.10+ standard library only).
- Fix **one issue per Pull Request** so reviews stay fast and clear.
- Always include at least one regression test covering the bug you fixed.
- Ensure your fix works across Windows, macOS, and Linux.

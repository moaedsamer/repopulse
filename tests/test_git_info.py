import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from repopulse import git_info


def fake_git(empty=False):
    def run(args, root):
        if args == ["rev-parse", "--is-inside-work-tree"]:
            return SimpleNamespace(stdout="true\n")
        if args[0] == "rev-parse":
            return SimpleNamespace(stdout="HEAD\n" if empty else "main\n")
        if args[0] == "symbolic-ref":
            return SimpleNamespace(stdout="main\n")
        if args[0] == "log":
            if empty:
                raise subprocess.CalledProcessError(128, "git log")
            return SimpleNamespace(stdout="abc123|init|2026-01-01\n")
        if args[0] == "status":
            return SimpleNamespace(stdout=" M tracked.py\nM  staged.py\n?? new.py\n")
        raise AssertionError(args)
    return run


class GitInfoTests(unittest.TestCase):
    def test_unstaged_modification_is_not_staged(self):
        with mock.patch.object(git_info, "_run_git", fake_git()):
            summary = git_info.get_git_info(Path("."))
        self.assertEqual(summary.modified_files, 1)
        self.assertEqual(summary.staged_files, 1)
        self.assertEqual(summary.untracked_files, 1)

    def test_empty_repo_does_not_crash(self):
        with mock.patch.object(git_info, "_run_git", fake_git(empty=True)):
            summary = git_info.get_git_info(Path("."))
        self.assertEqual(summary.branch, "main")
        self.assertEqual(summary.latest_commit_hash, "")


if __name__ == "__main__":
    unittest.main()

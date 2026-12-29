"""Baseline tests for repopulse.formatter."""

from __future__ import annotations

import unittest

from repopulse.formatter import (
    format_bytes,
    format_csv,
    format_json,
    format_markdown_table,
    format_table,
)


class TestFormatter(unittest.TestCase):
    def test_format_bytes_basic(self) -> None:
        self.assertEqual(format_bytes(512), "512 B")
        self.assertEqual(format_bytes(2048), "2.00 KB")
        self.assertEqual(format_bytes(0), "0 B")
        self.assertEqual(format_bytes(1023), "1023 B")
        self.assertEqual(format_bytes(1024), "1.00 KB")
        self.assertEqual(format_bytes(1024 * 1024), "1.00 MB")

    def test_format_bytes_negative_raises(self) -> None:
        for value in (-1, -2048, -(1024**3)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    format_bytes(value)

    def test_format_bytes_extremes(self) -> None:
        self.assertEqual(format_bytes(0), "0 B")
        self.assertEqual(format_bytes(1024**4), "1.00 TB")
        # Beyond the largest unit the value stays in TB.
        self.assertEqual(format_bytes(1024**5), "1024.00 TB")

    def test_format_table_and_markdown(self) -> None:
        table = format_table(["Name", "Count"], [["Python", 3]])
        self.assertIn("Name", table)
        self.assertIn("Python", table)
        md = format_markdown_table(["Name", "Count"], [["Python", 3]])
        self.assertIn("| Name | Count |", md)
        self.assertIn("| Python | 3 |", md)

    def test_format_csv_and_json(self) -> None:
        csv_text = format_csv(["File", "Lines"], [["app.py", 10]])
        self.assertEqual(csv_text, "File,Lines\napp.py,10")
        json_text = format_json({"ok": True})
        self.assertIn('"ok": true', json_text)

    def test_markdown_newlines_stay_in_one_row(self) -> None:
        md = format_markdown_table(["First\r\nlast", "Count"], [["a\rb\nc|d", 3]])
        self.assertEqual(md.splitlines(), [
            "| First<br>last | Count |",
            "| --- | --- |",
            r"| a<br>b<br>c\|d | 3 |",
        ])

    def test_format_markdown_table_escapes_pipes(self) -> None:
        md = format_markdown_table(["Name|Type", "Count"], [["a|b", 3]])
        self.assertIn("| Name\\|Type | Count |", md)
        self.assertIn("| a\\|b | 3 |", md)


if __name__ == "__main__":
        unittest.main()
    

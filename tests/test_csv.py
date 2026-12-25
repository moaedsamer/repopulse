import unittest

import csv
import io

from repopulse.formatter import format_csv


class CsvTests(unittest.TestCase):
    def test_round_trip_special_characters(self):
        headers = ["File", "Note, if any"]
        rows = [['src/a,b.py', 'Say "hello"'], ["a.py", "first\nsecond"]]
        stream = io.StringIO(format_csv(headers, rows), newline="")
        self.assertEqual(list(csv.reader(stream)), [headers, *rows])

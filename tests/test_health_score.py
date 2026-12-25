import unittest

from repopulse.analyzer import compute_health_score


class TestHealthScoreClamp(unittest.TestCase):
    def test_many_high_findings_not_negative(self):
        score, grade = compute_health_score(
            todo_count=100,
            large_file_count=10,
            duplicate_group_count=5,
            secret_count=5,
        )
        self.assertEqual(score, 0)
        self.assertEqual(grade, "F")

    def test_no_findings_perfect(self):
        score, grade = compute_health_score(
            todo_count=0,
            large_file_count=0,
            duplicate_group_count=0,
            secret_count=0,
        )
        self.assertEqual(score, 100)
        self.assertEqual(grade, "A")


if __name__ == "__main__":
    unittest.main()

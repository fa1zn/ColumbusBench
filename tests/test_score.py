import unittest
from unittest.mock import patch

import score


class ScoreTests(unittest.TestCase):
    def test_published_totals(self):
        rows = score.calculate()
        self.assertEqual(len(rows), 36)
        self.assertEqual(sum(r[2] for r in rows if r[0] == "Original"), 316)
        self.assertEqual(sum(r[2] for r in rows if r[0] == "Retry"), 347)
        self.assertIn(("Original", "GPT-6.1 Terra", 33, 81.610), rows)
        self.assertIn(("Original", "GPT-6.2 Sol", 33, 80.141), rows)

    def test_reject_duplicate(self):
        with self.assertRaises(ValueError):
            score.index([{"Case": "A"}, {"Case": "A"}], "Case")

    def test_reject_missing_or_changed_decisions(self):
        read = score.read
        for name in ("attempts", "retries", "scores"):
            with self.subTest(name=name):
                rows = read(name)
                if name == "scores":
                    rows[0]["Columbus_pct"] = "0"
                else:
                    rows.pop()
                with patch("score.read", side_effect=lambda n: rows if n == name else read(n)):
                    with self.assertRaises(ValueError):
                        score.calculate()

    def test_two_scheduling_examples(self):
        for case, counts in [("W10B", (16, 2, 0)), ("W18A", (0, 10, 8))]:
            results = [r["Outcome"] for r in score.read("attempts") if r["Case"] == case]
            self.assertEqual(tuple(results.count(k) for k in ("pass", "fail", "output_limit")), counts)

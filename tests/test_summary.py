"""The published numbers must be the ones the raw results give."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "eval"))
import summary  # noqa: E402


class SummaryTest(unittest.TestCase):
    def test_the_published_numbers_match_the_raw_results(self):
        self.assertEqual(json.loads(summary.TARGET.read_text()), summary.build())

    def test_a_changed_label_changes_the_numbers(self):
        rounds = summary.score_all()
        before = summary.arm_summary(rounds, "v2")["planted defects"]["weak test"]["found"]
        row = next(r for r in rounds[0].values() if r["arm"] == "v2" and "h3-4" in r["hits"])
        row["hits"].discard("h3-4")
        self.assertEqual(summary.arm_summary(rounds, "v2")["planted defects"]["weak test"]["found"], before - 1)


if __name__ == "__main__":
    unittest.main()

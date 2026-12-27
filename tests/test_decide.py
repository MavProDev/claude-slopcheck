"""The staged rule must stop, win and go on exactly where the plan says, and match the simulation that gave its error rates."""
import pathlib
import random
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "eval"), str(ROOT / "audit" / "design")]
import decide  # noqa: E402
import staged  # noqa: E402


def row(project, arm, hits, false=0):
    return {"project": project, "arm": arm, "hits": set(hits), "false": false}


class Decide(unittest.TestCase):
    def test_limits(self):
        for leads, answer in (([0], "stop"), ([1], "another round"), ([4], "another round"), ([5], "win"), ([1, 1], "stop"), ([2, 1], "another round"),
                              ([2, 3], "win"), ([2, 1, 1], "stop"), ([2, 1, 2], "win")):
            with self.subTest(leads):
                self.assertEqual(decide.decide([({"a": n}, 0, 0) for n in leads]), answer)

    def test_a_lead_on_few_projects_or_with_losses_is_no_win(self):
        self.assertEqual(decide.decide([({"a": 7, "b": -1, "c": -1}, 0, 0)]), "stop")
        self.assertEqual(decide.decide([({"a": 5}, 3, 0)]), "stop")
        self.assertEqual(decide.decide([({"a": 5}, 0, 5)]), "stop")

    def test_compare_counts_by_type(self):
        lead, lost, alarms = decide.compare([row("dev1", "v2", ["dev1-6", "dev1-1"], 1), row("dev1", "plain", ["dev1-1", "dev1-2"])])
        self.assertEqual((sum(lead.values()), lost, alarms), (1, 1, 1))
        with self.assertRaises(SystemExit):
            decide.compare([row("dev1", "v2", [])])

    def test_it_is_the_rule_that_was_simulated(self):
        rule = staged.RULES["0/5, 2/5, 5"]
        self.assertEqual((decide.LIMITS, decide.MAY_LOSE), rule)
        rng = random.Random(1)
        for _ in range(300):
            rounds = staged.trial(rng, .3, .3, .95, .02)
            won, used = staged.decide(rounds, rule)
            answer = decide.decide([(dict(enumerate(lead)), lost, 0) for lead, lost in rounds[:used]])
            self.assertEqual(answer == "win", won)


if __name__ == "__main__":
    unittest.main()

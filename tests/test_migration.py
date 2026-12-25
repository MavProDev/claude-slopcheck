"""Every item of version 1 appears once in the migration list, and every place it moved to exists."""
import csv
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "audit" / "design"))
import migration  # noqa: E402


class Migration(unittest.TestCase):
    def setUp(self):
        with (ROOT / "audit" / "MIGRATION-v1.csv").open(newline="") as file:
            self.rows = list(csv.DictReader(file))

    def test_every_legacy_item_is_listed_once(self):
        ids = [name for name, _, _ in migration.legacy()]
        self.assertEqual(len(ids), 158 + 25 + 19)
        self.assertEqual([r["legacy_id"] for r in self.rows], ids)

    def test_every_destination_is_in_the_skill(self):
        skill = " ".join((ROOT / "SKILL.md").read_text().split())
        self.assertEqual([r["legacy_id"] for r in self.rows if r["dest"] != "dropped" and r["dest"] not in skill], [])

    def test_every_drop_has_a_reason(self):
        self.assertEqual({r["reason"] for r in self.rows if r["dest"] == "dropped"} - set(migration.DROPPED.values()), set())


if __name__ == "__main__":
    unittest.main()

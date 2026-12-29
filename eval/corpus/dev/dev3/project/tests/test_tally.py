import os
import tempfile
import unittest

from tally import read_bill, settle, split


class TallyTest(unittest.TestCase):
    def bill(self, text):
        handle, path = tempfile.mkstemp()
        self.addCleanup(os.remove, path)
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        return path

    def test_split_adds_up_and_puts_odd_cents_first(self):
        self.assertEqual(split(100, 3), [34, 33, 33])
        self.assertEqual(split(0, 2), [0, 0])

    def test_split_needs_people(self):
        with self.assertRaises(ValueError):
            split(100, 0)

    def test_settle(self):
        self.assertEqual(settle({"ada": 90, "bob": 0, "cy": 0}), [("bob", "ada", 30), ("cy", "ada", 30)])

    def test_settle_returns_transfers(self):
        self.assertIsInstance(settle({"ada": 70, "bob": 20, "cy": 0}), list)

    def test_read_bill_adds_repeated_names(self):
        self.assertEqual(read_bill(self.bill("ada,50\n\nbob,20\nada,5\n")), {"ada": 55, "bob": 20})


if __name__ == "__main__":
    unittest.main()

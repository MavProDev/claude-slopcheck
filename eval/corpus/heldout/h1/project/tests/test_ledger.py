import unittest
from decimal import Decimal as D

from stockbook.errors import NotEnoughStock, StockError
from stockbook.ledger import Ledger


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.book = Ledger()
        self.book.add_item("bolt", "Bolt")

    def test_codes_are_kept_in_capitals(self):
        self.book.receive("Bolt", D(5), D(1), "2024-01-01", "shelf")
        self.assertEqual(self.book.balance("BOLT", "SHELF"), 5)

    def test_same_item_twice_is_refused(self):
        with self.assertRaises(StockError):
            self.book.add_item("BOLT", "Another bolt")

    def test_balance_by_location_and_day(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.transfer("BOLT", D(4), "2024-01-02", "MAIN", "SHELF")
        self.book.issue("BOLT", D(1), "2024-01-03", "SHELF")
        self.assertEqual(self.book.balance("BOLT"), 9)
        self.assertEqual(self.book.balance("BOLT", "MAIN"), 6)
        self.assertEqual(self.book.balance("BOLT", "SHELF"), 3)
        self.assertEqual(self.book.balance("BOLT", "SHELF", "2024-01-02"), 4)
        self.assertEqual(self.book.balance("BOLT", "SHELF", "2024-01-01"), 0)

    def test_issue_needs_stock_at_its_location(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        with self.assertRaises(NotEnoughStock):
            self.book.issue("BOLT", D(1), "2024-01-02", "SHELF")
        self.book.issue("BOLT", D(10), "2024-01-02")
        self.assertEqual(self.book.balance("BOLT"), 0)

    def test_earlier_issue_must_leave_enough_for_later_ones(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.issue("BOLT", D(8), "2024-01-05")
        with self.assertRaises(NotEnoughStock) as caught:
            self.book.issue("BOLT", D(3), "2024-01-03")
        self.assertEqual(caught.exception.day, "2024-01-05")
        self.assertEqual(len(self.book.movements), 2)

    def test_issue_before_the_receipt_is_refused(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-05")
        with self.assertRaises(NotEnoughStock):
            self.book.issue("BOLT", D(1), "2024-01-04")

    def test_transfer_and_adjustment_need_stock(self):
        self.book.receive("BOLT", D(2), D(1), "2024-01-01")
        with self.assertRaises(NotEnoughStock):
            self.book.transfer("BOLT", D(3), "2024-01-01", "MAIN", "SHELF")
        with self.assertRaises(NotEnoughStock):
            self.book.adjust("BOLT", D(-3), "2024-01-01")
        with self.assertRaises(StockError):
            self.book.transfer("BOLT", D(1), "2024-01-01", "MAIN", "main")

    def test_undo_takes_back_the_last_entry(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-05")
        self.book.receive("BOLT", D(7), D(1), "2024-01-01")
        self.assertEqual(self.book.undo().quantity, 7)
        self.assertEqual(self.book.balance("BOLT"), 10)
        self.book.undo()
        with self.assertRaises(StockError):
            self.book.undo()

    def test_number_is_not_given_out_again_after_undo(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.undo()
        self.assertEqual(self.book.receive("BOLT", D(1), D(1), "2024-01-01").number, 3)


if __name__ == "__main__":
    unittest.main()

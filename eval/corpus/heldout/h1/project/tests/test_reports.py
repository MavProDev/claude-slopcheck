import unittest
from decimal import Decimal as D

from stockbook import reports
from stockbook.ledger import Ledger


class ReportsTest(unittest.TestCase):
    def setUp(self):
        self.book = Ledger()
        self.book.add_item("BOLT", "Bolt", reorder=D(12))
        self.book.add_item("NUT", "Nut")

    def low(self):
        return [(item.sku, total) for item, total in reports.low_items(self.book)]

    def test_low_lists_an_item_that_is_down_to_its_level(self):
        self.book.receive("BOLT", D(30), D(1), "2024-01-01")
        self.book.issue("BOLT", D(20), "2024-01-02")
        self.assertEqual(self.low(), [("BOLT", D(10))])

    def test_low_counts_all_locations(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.receive("BOLT", D(10), D(1), "2024-01-01", "SHELF")
        self.assertEqual(self.low(), [])
        self.assertEqual(reports.low_report(self.book), "Nothing to order.")

    def test_low_leaves_out_items_without_a_level(self):
        self.assertEqual(self.low(), [("BOLT", D(0))])

    def test_stock_report(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.transfer("BOLT", D(4), "2024-01-02", "MAIN", "SHELF")
        self.assertEqual(reports.stock_report(self.book).splitlines(), [
            "SKU   NAME  LOCATION  QUANTITY  UNIT",
            "BOLT  Bolt  MAIN             6  pcs",
            "BOLT  Bolt  SHELF            4  pcs",
        ])
        self.assertEqual(reports.stock_report(self.book, "SHELF", "2024-01-01"), "No stock.")

    def test_history_is_by_day_and_can_be_narrowed(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-03")
        self.book.receive("NUT", D(10), D(1), "2024-01-02")
        self.book.receive("BOLT", D(5), D(1), "2024-01-01")

        def numbers(**options):
            return [m.number for m in reports.history(self.book, **options)]

        self.assertEqual(numbers(), [3, 2, 1])
        self.assertEqual(numbers(sku="BOLT"), [3, 1])
        self.assertEqual(numbers(since="2024-01-02"), [2, 1])

    def test_history_report(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.issue("BOLT", D(3), "2024-01-02", note="order 5")
        self.book.transfer("BOLT", D(2), "2024-01-03", "MAIN", "SHELF")
        self.assertEqual(reports.history_report(self.book).splitlines(), [
            "NO  DATE        KIND      SKU   QUANTITY  LOCATION      NOTE",
            " 1  2024-01-01  receive   BOLT        10  MAIN",
            " 2  2024-01-02  issue     BOLT        -3  MAIN          order 5",
            " 3  2024-01-03  transfer  BOLT         2  MAIN > SHELF",
        ])

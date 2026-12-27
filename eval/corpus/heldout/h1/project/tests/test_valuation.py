import unittest
from decimal import Decimal as D

from stockbook.ledger import Ledger
from stockbook.valuation import item_value, layers, stock_value


class ValuationTest(unittest.TestCase):
    def setUp(self):
        self.book = Ledger()
        self.book.add_item("BOLT", "Bolt")

    def test_oldest_goods_leave_first(self):
        self.book.receive("BOLT", D(10), D(2), "2024-01-01")
        self.book.receive("BOLT", D(10), D(3), "2024-01-02")
        self.book.issue("BOLT", D(12), "2024-01-03")
        self.assertEqual(layers(self.book, "BOLT"), [[D(8), D(3)]])
        self.assertEqual(item_value(self.book, "BOLT", "2024-01-02"), D(50))

    def test_order_is_by_day_not_by_entry(self):
        self.book.receive("BOLT", D(10), D(3), "2024-01-02")
        self.book.receive("BOLT", D(10), D(2), "2024-01-01")
        self.book.issue("BOLT", D(10), "2024-01-03")
        self.assertEqual(item_value(self.book, "BOLT"), D(30))

    def test_transfer_keeps_the_value(self):
        self.book.receive("BOLT", D(10), D(2), "2024-01-01")
        self.book.receive("BOLT", D(10), D(3), "2024-01-02")
        self.book.transfer("BOLT", D(15), "2024-01-03", "MAIN", "SHELF")
        self.assertEqual(item_value(self.book, "BOLT"), D(50))

    def test_adjustments(self):
        self.book.adjust("BOLT", D(1), "2024-01-01")
        self.assertEqual(item_value(self.book, "BOLT"), 0)
        self.book.receive("BOLT", D(10), D(2), "2024-01-02")
        self.book.adjust("BOLT", D(4), "2024-01-03")
        self.assertEqual(item_value(self.book, "BOLT"), D(28))
        self.book.adjust("BOLT", D(-3), "2024-01-04")
        self.assertEqual(item_value(self.book, "BOLT"), D(24))

    def test_total_is_the_sum_of_the_lines(self):
        self.book.add_item("NUT", "Nut")
        self.book.receive("BOLT", D(1), D("0.125"), "2024-01-01")
        self.book.receive("NUT", D(1), D("0.125"), "2024-01-01")
        rows, total = stock_value(self.book)
        self.assertEqual([value for _, _, value in rows], [D("0.13"), D("0.13")])
        self.assertEqual(total, D("0.26"))

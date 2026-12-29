import unittest
from datetime import date
from decimal import Decimal as D

from stockbook.errors import StockError
from stockbook.parsing import format_quantity, parse_code, parse_cost, parse_day, parse_quantity


class ParsingTest(unittest.TestCase):
    def test_quantities(self):
        self.assertEqual(parse_quantity(" 2.125 "), D("2.125"))
        self.assertEqual(parse_quantity("-3", signed=True), D(-3))
        for text in ("", "-3", "1.2345", "1e3", "NaN", "1,5", "."):
            with self.subTest(text), self.assertRaises(StockError):
                parse_quantity(text)

    def test_costs(self):
        self.assertEqual(parse_cost("0.1234"), D("0.1234"))
        for text in ("-1", "0.12345", "free"):
            with self.subTest(text), self.assertRaises(StockError):
                parse_cost(text)

    def test_days(self):
        today = date(2024, 5, 2)
        self.assertEqual(parse_day("2024-05-02", today), "2024-05-02")
        for text in ("2024-05-03", "2024-02-30", "yesterday"):
            with self.subTest(text), self.assertRaises(StockError):
                parse_day(text, today)

    def test_codes(self):
        self.assertEqual(parse_code(" ab-1.x "), "AB-1.X")
        for text in ("", "a b", "-a", "a/b"):
            with self.subTest(text), self.assertRaises(StockError):
                parse_code(text)

    def test_format(self):
        for text, shown in (("100", "100"), ("2.50", "2.5"), ("0.000", "0"), ("-3.0", "-3")):
            self.assertEqual(format_quantity(D(text)), shown)

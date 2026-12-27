import unittest
from datetime import date
from decimal import Decimal

from tallybill.errors import BillError
from tallybill.invoice import Invoice, build_invoice
from tallybill.rates import rate_for

from .helpers import Sandbox, entries_from, make_config

ISSUED = date(2026, 3, 31)


def bill(rows, group=False, **client):
    config = make_config(**client)
    return build_invoice("INV-1", config.clients["acme"], entries_from(rows, config), ISSUED, group)


class Rates(Sandbox):
    def test_person_and_day(self):
        acme = self.config.clients["acme"]
        self.assertEqual(rate_for(acme, "Ben", date(2026, 6, 30)), 90)
        self.assertEqual(rate_for(acme, "ANA", date(2026, 6, 30)), 120)
        self.assertEqual(rate_for(acme, "Ana", date(2026, 7, 1)), 100)

    def test_day_before_the_first_table(self):
        config = make_config(rates=[{"from": date(2026, 1, 1), "hourly": 90}])
        with self.assertRaisesRegex(BillError, "no rate for 2025-12-31"):
            rate_for(config.clients["acme"], "Ana", date(2025, 12, 31))


class Amounts(unittest.TestCase):
    def test_each_entry_is_rounded_up(self):
        invoice = bill(["2026-03-02,acme,Web,Ana,0:20,", "2026-03-03,acme,Web,Ana,0:20,"], increment=15)
        self.assertEqual([line.minutes for line in invoice.lines], [30, 30])
        self.assertEqual(invoice.subtotal, 100)

    def test_percentage_comes_off_before_tax(self):
        invoice = bill(["2026-03-02,acme,Web,Ana,2h,"], discount="10%", tax=20)
        self.assertEqual((invoice.discount, invoice.tax, invoice.total), (20, 36, 216))

    def test_fixed_discount(self):
        invoice = bill(["2026-03-02,acme,Web,Ana,2h,"], discount="49.50", tax=20)
        self.assertEqual(invoice.total, Decimal("180.60"))

    def test_fixed_discount_stops_at_the_subtotal(self):
        invoice = bill(["2026-03-02,acme,Web,Ana,0:30,"], discount=80, tax=20)
        self.assertEqual((invoice.discount, invoice.tax, invoice.total), (50, 0, 0))

    def test_discount_is_spread_over_exempt_work(self):
        rows = ["2026-03-02,acme,Web,Ana,3h,", "2026-03-02,acme,Course,Ana,1h,"]
        invoice = bill(rows, discount=40, tax=10, exempt_projects=["course"])
        self.assertEqual((invoice.tax, invoice.total), (27, 387))

    def test_tax_is_rounded_half_up(self):
        invoice = bill(["2026-03-02,acme,Web,Ana,0:06,"], tax="0.25")
        self.assertEqual(invoice.tax, Decimal("0.03"))

    def test_lines_are_in_order_of_day(self):
        invoice = bill(["2026-03-05,acme,Web,Ana,1h,", "2026-03-02,acme,Web,Ana,1h,"])
        self.assertEqual([line.day.day for line in invoice.lines], [2, 5])

    def test_survives_the_ledger_format(self):
        invoice = bill(["2026-03-02,acme,Web,Ana,1:20,Call"], tax="8.5", discount="5%")
        self.assertEqual(Invoice.from_dict(invoice.to_dict()), invoice)


class Terms(unittest.TestCase):
    def test_due_date_follows_the_terms_of_the_client(self):
        invoice = bill(["2026-03-02,acme,Web,Ana,1h,"], terms=14)
        self.assertEqual(invoice.due, date(2026, 4, 14))


class Grouping(unittest.TestCase):
    ROWS = [
        "2026-03-02,acme,Web,Ana,0:20,Menu",
        "2026-03-03,acme,web,ana,0:50,Search",
        "2026-03-03,acme,Web,Ben,1h,",
        "2026-03-04,acme,Course,Ana,1h,",
    ]

    def test_one_line_per_project_and_person(self):
        lines = bill(self.ROWS, group=True, increment=15).lines
        self.assertEqual(
            [(line.project, line.person, line.minutes) for line in lines],
            [("Web", "Ana", 90), ("Web", "Ben", 60), ("Course", "Ana", 60)],
        )

    def test_same_total_as_without(self):
        terms = {
            "increment": 15, "tax": 21, "discount": "10%", "exempt_projects": ["Course"],
            "rates": [{"hourly": 90, "people": {"Ana": 110}}],
        }
        self.assertEqual(bill(self.ROWS, group=True, **terms).total, bill(self.ROWS, **terms).total)

    def test_rate_change_between_grouped_entries(self):
        rates = [{"hourly": 90}, {"from": date(2026, 3, 3), "hourly": 120}]
        lines = bill(self.ROWS[:2], group=True, increment=60, rates=rates).lines
        self.assertEqual([line.amount for line in lines], [90, 120])

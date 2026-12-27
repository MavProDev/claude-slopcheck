import csv
import io
import json
import unittest

from .helpers import Sandbox

ANA = "2026-03-02,acme,Web,Ana,1h,Menu"
BEN = "2026-03-03,Acme Corp,Web,Ben,2h,Templates"
BIRCH = "2026-03-03,birch,Stock,Ben,1h,"


class Invoicing(Sandbox):
    def bill(self, *rows, day="2026-03-31", extra=()):
        return self.tally("invoice", self.write_csv(*rows), "--date", day, *extra)

    def numbers(self):
        return [invoice["number"] for invoice in self.ledger()["invoices"]]

    def test_text_invoice(self):
        code, out, _ = self.bill(ANA, BEN)
        self.assertEqual(code, 0)
        self.assertIn("INVOICE INV-2026-001", out)
        self.assertIn("Tax 20%", out)
        self.assertIn("360.00 EUR", out)

    def test_one_invoice_per_client(self):
        self.bill(ANA, BIRCH, BEN)
        self.assertEqual(self.numbers(), ["INV-2026-001", "INV-2026-002"])
        self.assertEqual([i["client"] for i in self.ledger()["invoices"]], ["acme", "birch"])

    def test_numbers_continue_and_restart_with_the_year(self):
        self.bill(ANA)
        self.bill(BEN)
        self.bill(BIRCH, day="2027-01-04")
        self.assertEqual(self.numbers(), ["INV-2026-001", "INV-2026-002", "INV-2027-001"])

    def test_numbers_continue_after_an_invoice_for_another_year(self):
        self.bill(ANA, day="2025-12-31")
        self.bill(BEN, day="2026-01-05")
        self.bill(BIRCH, day="2025-12-31")
        self.assertEqual(self.numbers(), ["INV-2025-001", "INV-2026-001", "INV-2025-002"])

    def test_entry_added_before_a_billed_one(self):
        self.bill(ANA)
        _, out, _ = self.bill(ANA.replace("Menu", "Forgotten"), ANA)
        self.assertIn("Forgotten", out)
        self.assertNotIn("Menu", out)

    def test_longer_export_bills_only_the_new_entries(self):
        self.bill(ANA, ANA)
        code, out, _ = self.bill(ANA, ANA, BEN)
        self.assertEqual(code, 0)
        self.assertNotIn("Menu", out)
        self.assertIn("Templates", out)
        self.assertEqual(self.bill(ANA, ANA, BEN)[1], "Nothing to bill.\n")

    def test_dry_run_shows_the_real_numbers_and_writes_nothing(self):
        folder = self.root / "out"
        _, preview, _ = self.bill(ANA, BIRCH, extra=["--dry-run", "--out", str(folder)])
        self.assertFalse(self.ledger_path.exists() or folder.exists())
        self.assertEqual(self.bill(ANA, BIRCH)[1], preview)

    def test_files(self):
        folder = self.root / "out" / "march"
        _, out, _ = self.bill(ANA, extra=["--format", "json", "--out", str(folder)])
        self.assertEqual(out, "INV-2026-001  acme  144.00 EUR\n")
        data = json.loads((folder / "INV-2026-001.json").read_text())
        self.assertEqual((data["total"], data["currency"]), ("144.00", "EUR"))

    def test_client_and_period(self):
        self.bill(ANA, BEN, BIRCH, extra=["--client", "ACME LTD", "--until", "2026-03-02"])
        (invoice,) = self.ledger()["invoices"]
        self.assertEqual([line["note"] for line in invoice["lines"]], ["Menu"])

    def test_faulty_entry_stops_everything(self):
        code, _, err = self.bill(ANA, "2026-03-40,birch,Stock,Ben,1h,")
        self.assertEqual(code, 1)
        self.assertIn("line 3: not a date", err)
        self.assertFalse(self.ledger_path.exists())


class LedgerCommands(Sandbox):
    def setUp(self):
        super().setUp()
        self.csv = self.write_csv(ANA, BIRCH)
        self.tally("invoice", self.csv, "--date", "2026-03-31")

    def test_void_releases_the_entries_but_not_the_number(self):
        self.assertEqual(self.tally("void", "INV-2026-001")[0], 0)
        _, out, _ = self.tally("invoice", self.csv, "--date", "2026-04-01")
        self.assertIn("INV-2026-003", out)
        self.assertIn("Menu", out)
        self.assertNotIn("Stock", out)

    def test_only_open_invoices_change(self):
        self.tally("paid", "INV-2026-001")
        code, _, err = self.tally("void", "INV-2026-001")
        self.assertEqual((code, err), (1, "tallybill: INV-2026-001 is already paid\n"))
        self.assertEqual(self.tally("paid", "INV-2026-009")[0], 1)

    def test_overdue(self):
        self.tally("paid", "INV-2026-002")
        self.assertEqual(self.tally("list", "--overdue", "--date", "2026-04-30")[1], "No invoices.\n")
        _, out, _ = self.tally("list", "--overdue", "--date", "2026-05-01")
        self.assertIn("INV-2026-001", out)
        self.assertNotIn("INV-2026-002", out)

    def test_show_keeps_the_old_rates(self):
        _, before, _ = self.tally("show", "INV-2026-001")
        text = self.config_path.read_text()
        self.config_path.write_text(text.replace("Ana = 120", "Ana = 150"))
        self.assertEqual(self.tally("show", "INV-2026-001")[1], before)

    def test_register(self):
        self.tally("void", "INV-2026-002")
        rows = list(csv.DictReader(io.StringIO(self.tally("register", "--year", "2026")[1])))
        self.assertEqual([row["status"] for row in rows], ["open", "void"])
        self.assertEqual(rows[0]["total"], "144.00")
        self.assertEqual(self.tally("register", "--year", "2025")[1].count("\n"), 1)

    def test_unbilled(self):
        path = self.write_csv(ANA, BEN)
        self.assertEqual(self.tally("unbilled", path)[1].split(), ["acme", "2:00", "180.00", "EUR"])


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from stockbook import storage
from stockbook.errors import StockError
from stockbook.ledger import Ledger


class StorageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "stock.json"
        self.book = Ledger()
        self.book.add_item("WIRE", "Wire, 2 mm\u00b2", "m", D("20.5"))
        self.book.add_item("BOLT", "Bolt")
        self.book.receive("WIRE", D("100.25"), D("0.4"), "2024-01-02", note="first")
        self.book.transfer("WIRE", D("50"), "2024-01-03", "MAIN", "SHELF")

    def test_round_trip(self):
        storage.save(self.book, self.path)
        again = storage.load(self.path)
        self.assertEqual(again.items, self.book.items)
        self.assertEqual(again.movements, self.book.movements)
        self.assertEqual(again.next_number, 3)

    def test_missing_file_is_an_empty_book(self):
        self.assertEqual(storage.load(self.path).items, {})

    def test_previous_book_is_kept_as_backup(self):
        storage.save(self.book, self.path)
        before = self.path.read_bytes()
        self.assertFalse(storage.backup_path(self.path).exists())
        self.book.issue("WIRE", D(1), "2024-01-04")
        storage.save(self.book, self.path)
        self.assertEqual(storage.backup_path(self.path).read_bytes(), before)
        self.assertNotEqual(self.path.read_bytes(), before)

    def test_failed_save_leaves_the_book_as_it_was(self):
        storage.save(self.book, self.path)
        before = self.path.read_bytes()
        self.book.issue("WIRE", D(1), "2024-01-04")
        with mock.patch("stockbook.storage.json.dumps", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                storage.save(self.book, self.path)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.path.with_name("stock.json.tmp").exists())

    def test_version_1_is_read(self):
        self.path.write_text(json.dumps({
            "version": 1,
            "items": [{"sku": "BOLT", "name": "Bolt", "unit": "pcs"}],
            "movements": [
                {"number": 4, "day": "2023-01-01", "kind": "receive", "sku": "BOLT",
                 "quantity": "10", "cost": "1.5", "note": ""},
            ],
        }))
        book = storage.load(self.path)
        self.assertEqual(book.balance("BOLT", "MAIN"), 10)
        self.assertEqual(book.next_number, 5)
        self.assertIsNone(book.items["BOLT"].reorder)

    def test_other_files_are_refused(self):
        for text in ("", "[]", "{}", '{"version": 3}', '{"version": 2, "items": 5}'):
            with self.subTest(text):
                self.path.write_text(text)
                with self.assertRaises(StockError):
                    storage.load(self.path)

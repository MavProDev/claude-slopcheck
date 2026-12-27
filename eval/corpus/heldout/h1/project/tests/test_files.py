import io
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from stockbook.errors import StockError
from stockbook.exporter import export_movements
from stockbook.importer import import_receipts
from stockbook.ledger import Ledger
from stockbook.stocktake import apply_counts, read_sheet, write_sheet


class FilesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "lines.csv"
        self.book = Ledger()
        self.book.add_item("BOLT", "Bolt")
        self.book.add_item("WIRE", "Wire", "m")

    def write(self, *lines, encoding="utf-8"):
        self.path.write_text("\n".join(lines) + "\n", encoding=encoding)

    def test_import(self):
        self.write("Note,SKU,cost,quantity,date,colour", "a,bolt,0.5,10,,red", "",
                   "b,WIRE,2,1.5,2024-01-01,", encoding="utf-8-sig")
        first, second = import_receipts(self.book, self.path, "2024-02-02")
        self.assertEqual((first.sku, first.quantity, first.cost, first.day, first.location),
                         ("BOLT", D(10), D("0.5"), "2024-02-02", "MAIN"))
        self.assertEqual((second.quantity, second.day, second.note), (D("1.5"), "2024-01-01", "b"))

    def test_import_is_all_or_nothing(self):
        for bad in ("NUT,1,1", "BOLT,0,1", "BOLT,1,", "BOLT,1,1,1"):
            with self.subTest(bad):
                self.write("sku,quantity,cost", "BOLT,1,1", bad)
                with self.assertRaisesRegex(StockError, "line 3"):
                    import_receipts(self.book, self.path, "2024-02-02")
                self.assertEqual(self.book.movements, [])

    def test_missing_column(self):
        self.write("sku,quantity", "BOLT,1")
        with self.assertRaisesRegex(StockError, "cost"):
            import_receipts(self.book, self.path, "2024-02-02")

    def test_sheet(self):
        out = io.StringIO()
        write_sheet(self.book, "shelf", out)
        self.assertEqual(out.getvalue().splitlines(), [
            "sku,name,unit,location,counted", "BOLT,Bolt,pcs,SHELF,", "WIRE,Wire,m,SHELF,"])

    def test_count_corrects_the_book(self):
        self.book.receive("BOLT", D(10), D(1), "2024-01-01")
        self.book.receive("BOLT", D(5), D(1), "2024-01-01", "SHELF")
        self.book.receive("WIRE", D(3), D(1), "2024-01-01")
        self.write("sku,location,counted", "bolt,main,8", "BOLT,SHELF,5", "WIRE,MAIN,")
        counts = read_sheet(self.book, self.path)
        self.assertEqual(len(counts), 2)
        done = apply_counts(self.book, counts, "2024-01-31")
        self.assertEqual([(m.sku, m.location, m.quantity, m.day) for m in done],
                         [("BOLT", "MAIN", D(-2), "2024-01-31")])
        self.assertEqual(self.book.balance("BOLT"), 13)
        self.assertEqual(self.book.balance("WIRE"), 3)

    def test_bad_sheets(self):
        for bad in ("BOLT,MAIN,5", "BOLT,SHELF,1.5", "NUT,MAIN,1", "BOLT,,1"):
            with self.subTest(bad):
                self.write("sku,location,counted", "BOLT,MAIN,4", bad)
                with self.assertRaisesRegex(StockError, "line 3"):
                    read_sheet(self.book, self.path)

    def test_export(self):
        self.book.receive("BOLT", D(10), D("0.50"), "2024-01-02", note="a, b")
        self.book.transfer("BOLT", D(4), "2024-01-03", "MAIN", "SHELF")
        out = io.StringIO()
        export_movements(self.book, out)
        self.assertEqual(out.getvalue().splitlines()[1:], [
            '1,2024-01-02,receive,BOLT,Bolt,10,pcs,MAIN,,0.50,"a, b"',
            "2,2024-01-03,transfer,BOLT,Bolt,4,pcs,MAIN,SHELF,,",
        ])

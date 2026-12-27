import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from stockbook.cli import main


class CliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "stock.json"

    def run_cli(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main(["--file", str(self.path), *args])
            except SystemExit as stop:
                code = stop.code
        self.assertEqual(code, status, err.getvalue())
        return out.getvalue() if status == 0 else err.getvalue()

    def test_a_working_day(self):
        self.run_cli("add", "bolt", "Bolt", "--reorder", "10")
        self.run_cli("receive", "bolt", "50", "--cost", "0.2", "--date", "2024-01-01")
        self.run_cli("transfer", "bolt", "20", "main", "shelf", "--date", "2024-01-02")
        self.run_cli("issue", "bolt", "15", "--location", "shelf", "--date", "2024-01-03")
        said = self.run_cli("adjust", "bolt", "-1", "--date", "2024-01-03")
        self.assertEqual(said, "Recorded #4. BOLT in stock: 34 pcs.\n")
        self.assertIn("6.80", self.run_cli("value"))
        self.assertIn("10.00", self.run_cli("value", "--as-of", "2024-01-02"))
        self.assertEqual(self.run_cli("low"), "Nothing to order.\n")
        self.assertEqual(self.run_cli("undo"), "Took back #4: adjust BOLT.\n")
        self.assertIn("  30  pcs", self.run_cli("stock", "--location", "main"))

    def test_edit(self):
        self.run_cli("add", "bolt", "Bolt")
        self.run_cli("edit", "bolt", "--name", "Bolt M8", "--reorder", "5")
        self.assertRegex(self.run_cli("items"), r"BOLT +Bolt M8 +pcs +5\n")
        self.run_cli("edit", "bolt", "--reorder", "none")
        self.assertRegex(self.run_cli("items"), r"BOLT +Bolt M8 +pcs +-\n")
        self.run_cli("edit", "bolt", status=1)

    def test_refused_command_changes_nothing(self):
        self.run_cli("add", "bolt", "Bolt")
        self.run_cli("receive", "bolt", "5", "--cost", "1")
        before = self.path.read_bytes()
        self.assertIn("not enough BOLT at MAIN", self.run_cli("issue", "bolt", "6", status=1))
        self.assertIn("whole pcs", self.run_cli("issue", "bolt", "1.5", status=1))
        self.run_cli("receive", "bolt", "5", "--cost", "1", "--date", "2999-01-01", status=1)
        self.run_cli("receive", "nut", "5", "--cost", "1", status=1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_wrong_command_line(self):
        self.run_cli("history", "--limit", "0", status=2)
        self.run_cli("receive", "bolt", "5", status=2)
        self.run_cli(status=2)

    def test_reading_does_not_create_the_book(self):
        self.assertEqual(self.run_cli("stock"), "No stock.\n")
        self.assertFalse(self.path.exists())

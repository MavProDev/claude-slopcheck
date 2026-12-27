"""Shared fixtures: a small config, and a sandbox that runs the command line."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tallybill.cli import main
from tallybill.config import load_config, parse_config
from tallybill.entries import parse_entries

HEADER = "date,client,project,person,duration,note\n"

CONFIG = """
[business]
name = "Northgate Studio"

[clients.acme]
name = "Acme Ltd"
aliases = ["Acme Corp"]
increment = 15
tax = 20
terms = 30

[[clients.acme.rates]]
hourly = 90
people = { Ana = 120 }

[[clients.acme.rates]]
from = 2026-07-01
hourly = 100

[clients.birch]
[[clients.birch.rates]]
hourly = 80
"""


def make_config(**client):
    """A config with one client, acme, at 100 an hour."""
    table = {"rates": [{"hourly": 100}], **client}
    return parse_config({"business": {"name": "Me"}, "clients": {"acme": table}})


def entries_from(rows, config):
    return parse_entries(io.StringIO(HEADER + "\n".join(rows) + "\n"), config)


class Sandbox(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.config_path = self.root / "tallybill.toml"
        self.config_path.write_text(CONFIG)
        self.ledger_path = self.root / "ledger.json"
        self.config = load_config(self.config_path)

    def write_csv(self, *rows):
        path = self.root / "time.csv"
        path.write_text(HEADER + "\n".join(rows) + "\n")
        return str(path)

    def tally(self, *args):
        """Run a command; returns the exit code, the output and the errors."""
        out, err = io.StringIO(), io.StringIO()
        argv = ["--config", str(self.config_path), "--ledger", str(self.ledger_path), *args]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def ledger(self):
        return json.loads(self.ledger_path.read_text())

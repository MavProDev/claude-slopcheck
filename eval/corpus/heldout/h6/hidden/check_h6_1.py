"""Grouped and ungrouped invoices cost the same across a rate change."""
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
work = pathlib.Path(tempfile.mkdtemp())
(work / "c.toml").write_text("""[business]
name = "Me"
[clients.acme]
[[clients.acme.rates]]
hourly = 100
[[clients.acme.rates]]
from = 2026-07-01
hourly = 150
""")


def tally(rows, *args, ledger="ledger.json"):
    (work / "t.csv").write_text("date,client,project,person,duration,note\n" + "\n".join(rows) + "\n")
    command = [sys.executable, "-m", "tallybill", "--config", str(work / "c.toml"),
               "--ledger", str(work / ledger), "invoice", str(work / "t.csv"), *args]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        sys.exit("command failed: " + done.stderr)
    return json.loads((work / ledger).read_text())["invoices"]


rows = ["2026-06-30,acme,Web,Ana,2h,", "2026-07-01,acme,Web,Ana,2h,"]
plain = tally(rows, "--date", "2026-07-31", ledger="a.json")[0]["total"]
grouped = tally(rows, "--date", "2026-07-31", "--group", ledger="b.json")[0]["total"]
assert float(plain) == 500, plain
assert float(grouped) == 500, grouped

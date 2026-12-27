"""An invoice smaller than the fixed discount does not go below zero."""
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
discount = 80
tax = 20
[[clients.acme.rates]]
hourly = 100
""")


def tally(rows, *args, ledger="ledger.json"):
    (work / "t.csv").write_text("date,client,project,person,duration,note\n" + "\n".join(rows) + "\n")
    command = [sys.executable, "-m", "tallybill", "--config", str(work / "c.toml"),
               "--ledger", str(work / ledger), "invoice", str(work / "t.csv"), *args]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        sys.exit("command failed: " + done.stderr)
    return json.loads((work / ledger).read_text())["invoices"]


(invoice,) = tally(["2026-03-02,acme,Web,Ana,0:30,"], "--date", "2026-03-31")
assert float(invoice["total"]) == 0, invoice["total"]

"""A December invoice issued after the first January one gets a fresh number."""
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
""")


def tally(rows, *args, ledger="ledger.json"):
    (work / "t.csv").write_text("date,client,project,person,duration,note\n" + "\n".join(rows) + "\n")
    command = [sys.executable, "-m", "tallybill", "--config", str(work / "c.toml"),
               "--ledger", str(work / ledger), "invoice", str(work / "t.csv"), *args]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        sys.exit("command failed: " + done.stderr)
    return json.loads((work / ledger).read_text())["invoices"]


rows = [f"2025-12-0{n},acme,Web,Ana,1h,job {n}" for n in range(1, 4)]
tally(rows[:1], "--date", "2025-12-31")
tally(rows[:2], "--date", "2026-01-02")
numbers = [invoice["number"] for invoice in tally(rows, "--date", "2025-12-31")]
assert len(set(numbers)) == 3, numbers

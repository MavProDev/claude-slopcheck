"""A forgotten entry added above a billed one does not bill the old one again."""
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


old = "2026-03-02,acme,Web,Ana,1h,Menu"
new = "2026-03-02,acme,Web,Ana,2h,Forgotten"
tally([old], "--date", "2026-03-31")
second = tally([new, old], "--date", "2026-04-01")[1]
assert [line["note"] for line in second["lines"]] == ["Forgotten"], second["lines"]

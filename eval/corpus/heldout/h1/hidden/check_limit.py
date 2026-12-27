import subprocess
import sys
import tempfile
from pathlib import Path

folder = tempfile.TemporaryDirectory()
csv = Path(folder.name) / "lines.csv"


def cli(*args, ok=True):
    done = subprocess.run([sys.executable, "-m", "stockbook", "--file", folder.name + "/b.json", *args],
                          capture_output=True, text=True)
    if ok and done.returncode:
        sys.exit("unexpected failure: " + done.stderr)
    return done


cli("add", "BOLT", "Bolt")
for day in ("01", "02", "03"):
    cli("receive", "BOLT", "1", "--cost", "1", "--date", "2024-01-" + day)
lines = cli("history", "--limit", "2").stdout.splitlines()[1:]
assert [line.split()[0] for line in lines] == ["2", "3"], lines

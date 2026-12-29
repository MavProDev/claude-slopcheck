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
cli("receive", "BOLT", "1", "--cost", "1")
cli("receive", "BOLT", "2", "--cost", "1")
cli("undo")
said = cli("receive", "BOLT", "3", "--cost", "1").stdout
assert "#3." in said, said

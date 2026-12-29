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
cli("add", "WIRE", "Wire", "--unit", "m")
csv.write_text("sku,quantity,cost\nWIRE,2.5,1\nBOLT,3,1\n")
cli("import", str(csv))
csv.write_text("sku,quantity,cost\nBOLT,2.5,1\n")
done = cli("import", str(csv), ok=False)
assert done.returncode == 1 and "line 2" in done.stderr, done

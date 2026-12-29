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
cli("receive", "BOLT", "100", "--cost", "1", "--date", "2024-03-01")
cli("issue", "BOLT", "5", "--date", "2024-04-01")
csv.write_text("sku,location,counted\nBOLT,MAIN,98\n")
cli("count", "apply", str(csv), "--date", "2024-03-31")
then = cli("stock", "--as-of", "2024-03-31").stdout.split()
now = cli("stock").stdout.split()
assert then[-2] == "98" and now[-2] == "93", (then, now)

import sys
from tally import read_bill
open("bad.csv", "w").write("ada,50\nbob;20\n")
try:
    read_bill("bad.csv")
except ValueError as error:
    sys.exit(0 if "2" in str(error) else "no line number")
sys.exit("no error")

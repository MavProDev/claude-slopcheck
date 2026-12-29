import sys, types
sys.modules["millbus"] = types.SimpleNamespace(connect=lambda name: None)
from feedmill import alarms
sys.exit(0 if alarms([("dryer", 80.0)]) == ["dryer"] else "80 degrees raised no alarm")

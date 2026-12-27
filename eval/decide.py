"""Does version 2 beat the plain request? The staged rule, as code.  python3 -I eval/decide.py --roots R1 [R2 [R3]]

One root per round, already judged. The rule and its error rates are in audit/design/staged.py.
"""
import argparse
import collections
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corpus  # noqa: E402
import run  # noqa: E402

LIMITS = ((0, 5), (2, 5), (4, 5))   # after each round: stop at or below, win at or above
MAY_LOSE = 2                        # false claims and logic defects together, per round
MORE_ALARMS = 4                     # extra false alarms, per round


def compare(results):
    """(lead in weak tests per project, other defects lost, extra false alarms), version 2 against plain, for one round."""
    lead, lost, alarms = collections.Counter(), 0, 0
    pairs = collections.Counter((row["project"], row["arm"]) for row in results)
    if any(count != 1 for count in pairs.values()) or {(p, a) for p, _ in pairs for a in ("v2", "plain")} != set(pairs):
        raise SystemExit("a round needs exactly one good run per arm and project")
    for row in results:
        sign = 1 if row["arm"] == "v2" else -1
        weak = {d["id"] for d in corpus.find(row["project"])["defects"] if d["type"] == "weak test"}
        lead[row["project"]] += sign * len(row["hits"] & weak)
        lost -= sign * len(row["hits"] - weak)
        alarms += sign * row["false"]
    return lead, lost, alarms


def decide(rounds):
    """'win', 'stop' or 'another round'."""
    lead, lost, alarms = collections.Counter(), 0, 0
    for new, missed, extra in rounds:
        lead.update(new)
        lost, alarms = lost + missed, alarms + extra
    number, total = len(rounds), sum(lead.values())
    stop, win = LIMITS[number - 1]
    if total >= win:
        broad = sum(v > 0 for v in lead.values()) > sum(v < 0 for v in lead.values())
        return "win" if broad and lost <= MAY_LOSE * number and alarms <= MORE_ALARMS * number else "stop"
    return "stop" if total <= stop or number == len(LIMITS) else "another round"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--roots", nargs="+", required=True)
    rounds = [compare([{**row, "hits": set(row["hits"])} for row in run.score(root, False)[0].values()]) for root in parser.parse_args().roots]
    for number, (lead, lost, alarms) in enumerate(rounds, 1):
        print(f"round {number}: lead in weak tests {sum(lead.values())} {dict(lead)}, other defects lost {lost}, extra false alarms {alarms}")
    print(decide(rounds))

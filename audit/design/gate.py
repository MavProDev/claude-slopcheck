"""How often would a version 2 that only equals the plain request pass "beats plain" by luck?

Run: python3 -I audit/design/gate.py [find rates of false claims, weak tests and logic, false alarms a run, share of missed
claims called true]

The rule is in audit/03-PLAN.md, section 10. Same model as release_rule.py: both arms meet the same defects, 3 runs each,
and share each defect's difficulty. A false claim that a run misses is called true some of the time; otherwise it isn't
mentioned. The defaults are guesses until the uncounted plain runs give real rates.
"""
import random
import sys
from multiprocessing import Pool

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_rule import RUNS, alarms  # noqa: E402

# False claims, weak tests, logic defects in each of the 6 projects that have any.
PROJECTS = [(3, 2, 1), (3, 1, 2), (3, 2, 1), (3, 1, 2), (3, 2, 1), (3, 1, 2)]
TRIALS, SEED = 8000, 20261227
FEWER_LOGIC, MORE_ALARMS = 2, 11
# name: (extra false claims found, extra weak tests found, fewer false claims called true, how many of the three are needed)
RULES = {"as set, any 1 of 3": (6, 3, 6, 1), "tighter, any 1 of 3": (8, 5, 8, 1), "tightest, any 1 of 3": (9, 6, 9, 1),
         "as set, any 2 of 3": (6, 3, 6, 2)}


def hits(rng, chance):
    return sum(rng.random() < chance for _ in range(RUNS))


def trial(rng, base, alarm, called_true, gains):
    """Version 2 minus plain, per project: false claims found, weak tests found, fewer called true, logic found."""
    rows = []
    for counts in PROJECTS:
        diff = [0, 0, 0, 0]
        for kind, count in enumerate(counts):
            for _ in range(count):
                chance = rng.betavariate(base[kind] * 3, (1 - base[kind]) * 3)
                plain, second = hits(rng, chance), hits(rng, min(.99, chance + gains[kind]))
                diff[(0, 1, 3)[kind]] += second - plain
                if kind == 0:
                    diff[2] += sum(rng.random() < called_true for _ in range(RUNS - plain))
                    diff[2] -= sum(rng.random() < called_true for _ in range(RUNS - second))
        rows.append(diff)
    return rows, alarms(rng, alarm) - alarms(rng, alarm)


def passes(rows, extra_alarms, rule):
    *margins, needed = rule
    won = 0
    for part, margin in enumerate(margins):
        values = [row[part] for row in rows]
        won += sum(values) >= margin and sum(v > 0 for v in values) > sum(v < 0 for v in values)
    return won >= needed and sum(row[3] for row in rows) >= -FEWER_LOGIC and extra_alarms <= MORE_ALARMS


def rates(case):
    base, alarm, called_true, gains = case
    rng = random.Random(SEED)
    trials = [trial(rng, base, alarm, called_true, gains) for _ in range(TRIALS)]
    return [sum(passes(rows, extra, rule) for rows, extra in trials) / TRIALS for rule in RULES.values()]


if __name__ == "__main__":
    *base, alarm, called_true = map(float, sys.argv[1:6]) if len(sys.argv) > 5 else (.6, .6, .6, .5, .5)
    cases = [("equal", (0, 0, 0)), ("10 points more false claims", (.1, 0, 0)), ("20 points more false claims", (.2, 0, 0)),
             ("20 points more weak tests", (0, .2, 0)), ("30 points more weak tests", (0, .3, 0)), ("40 points more weak tests", (0, .4, 0)), ("10 points more of everything", (.1, .1, .1)),
             ("20 points more of everything", (.2, .2, .2))]
    with Pool(4) as pool:
        table = pool.map(rates, [(base, alarm, called_true, gains) for _, gains in cases])
    print(f"find rates {base}, {alarm} false alarms a run, {called_true:.0%} of missed claims called true")
    print(f"{'version 2 finds':32}" + "".join(f"{name:>22}" for name in RULES))
    for (name, _), row in zip(cases, table):
        print(f"{name:32}" + "".join(f"{value:22.1%}" for value in row))

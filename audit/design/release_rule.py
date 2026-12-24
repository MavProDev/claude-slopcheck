"""Error rates of the 2.0 release rule. Run: python3 -I audit/design/release_rule.py

Each version meets the same defects, 3 runs each. A defect's difficulty is shared by both
versions (beta spread), so results are paired, as in the real evaluation.
"""
import math
import random

DEFECTS, PROJECTS, RUNS, TRIALS, SEED = 24, 8, 3, 20000, 20261224
MISS_MARGIN = 6     # version 2 may have at most this many fewer hits, of 72
ALARM_MARGIN = 8    # and at most this many more false alarms, over 24 runs


def poisson(rng, mean):
    limit, k, p = math.exp(-mean), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def shifted(p, delta):
    return min(0.99, max(0.01, p + delta))


def pass_rate(base, delta, alarms1, alarms2):
    rng = random.Random(SEED)
    passed = 0
    for _ in range(TRIALS):
        hits1 = hits2 = 0
        for _ in range(DEFECTS):
            p = rng.betavariate(base * 3, (1 - base) * 3)
            hits1 += sum(rng.random() < p for _ in range(RUNS))
            hits2 += sum(rng.random() < shifted(p, delta) for _ in range(RUNS))
        fa1 = sum(poisson(rng, alarms1) for _ in range(PROJECTS * RUNS))
        fa2 = sum(poisson(rng, alarms2) for _ in range(PROJECTS * RUNS))
        passed += hits2 >= hits1 - MISS_MARGIN and fa2 <= fa1 + ALARM_MARGIN
    return passed / TRIALS


if __name__ == "__main__":
    print(f"margins: {MISS_MARGIN} hits of {DEFECTS * RUNS}, {ALARM_MARGIN} false alarms over {PROJECTS * RUNS} runs")
    for name, *case in [
        ("equal", .6, 0, .5, .5),
        ("version 2 finds 10 points more", .6, .10, .5, .5),
        ("version 2 finds 10 points fewer", .6, -.10, .5, .5),
        ("version 2 finds 20 points fewer", .6, -.20, .5, .5),
        ("same finds, twice the false alarms", .6, 0, .5, 1.0),
        ("same finds, three times the false alarms", .6, 0, .5, 1.5),
    ]:
        print(f"{pass_rate(*case):6.1%}  {name}")

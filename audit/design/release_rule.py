"""Error rates of the 2.0 release rule. Run: python3 -I audit/design/release_rule.py

Each version meets the same defects, 3 runs each. A defect's difficulty is shared by both
versions (beta spread), so results are paired, as in the real evaluation.
"""
import math
import random

DEFECTS, PROJECTS, RUNS, TRIALS, SEED = 24, 8, 3, 20000, 20261224
MISS_MARGIN = 6     # version 2 may have at most this many fewer hits, of 72
ALARM_MARGIN = 8    # and at most this many more false alarms, over 24 runs
PROOFS, PROOF_BAR = 40, 0.80        # share of version 2's proofs that must check out (40 is a guess)
CLAIM_CHANCES, HELD_LIMIT = 36, 4   # seeded false claims x runs; how many version 2 may call "held"


def poisson(rng, mean):
    limit, k, p = math.exp(-mean), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def shifted(p, delta):
    return min(0.99, max(0.01, p + delta))


def pass_rate(base, delta, alarms1, alarms2, proof=.95, held=.05):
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
        good = sum(rng.random() < proof for _ in range(PROOFS))
        wrong_held = sum(rng.random() < held for _ in range(CLAIM_CHANCES))
        passed += (hits2 >= hits1 - MISS_MARGIN and fa2 <= fa1 + ALARM_MARGIN
                   and good >= PROOF_BAR * PROOFS and wrong_held <= HELD_LIMIT)
    return passed / TRIALS


if __name__ == "__main__":
    print(f"margins: {MISS_MARGIN} hits of {DEFECTS * RUNS}, {ALARM_MARGIN} false alarms over {PROJECTS * RUNS} runs")
    for name, *case in [
        ("equal", .6, 0, .5, .5),
        ("version 2 finds 10 points more", .6, .10, .5, .5),
        ("version 2 finds 10 points fewer", .6, -.10, .5, .5),
        ("version 2 finds 20 points fewer", .6, -.20, .5, .5),
        ("version 2 finds half as many", .6, -.30, .5, .5),
        ("same finds, twice the false alarms", .6, 0, .5, 1.0),
        ("same finds, three times the false alarms", .6, 0, .5, 1.5),
        ("same finds, 30% of proofs don't check out", .6, 0, .5, .5, .70),
        ("same finds, 20% of false claims called held", .6, 0, .5, .5, .95, .20),
    ]:
        print(f"{pass_rate(*case):6.1%}  {name}")

"""A staged version of the counted runs: stop as soon as the answer is clear.  python3 -I audit/design/staged.py

The uncounted plain runs found every false claim and every logic defect, but few weak tests. So weak tests decide, and the rest
is a guard. One round is one run per arm on each of the 8 projects (16 runs). After each round, version 2's lead in weak tests
found (9 chances a round) either decides or calls for another round, up to 3.
"""
import random
from multiprocessing import Pool

WEAK = (2, 1, 2, 1, 2, 1)       # weak tests in each project that has defects
OTHER = 27                      # false claims and logic defects together
TRIALS, SEED = 20000, 20261227
# name: ((stop at or below, win at or above) after each round, most other defects version 2 may lose per round)
RULES = {
    "0/5, 2/5, 5": (((0, 5), (2, 5), (4, 5)), 2),
    "0/5, 1/6, 6": (((0, 5), (1, 6), (5, 6)), 2),
    "0/5, 2/6, 7": (((0, 5), (2, 6), (6, 7)), 2),
    "all 3 rounds, 5": (((-99, 99), (-99, 99), (4, 5)), 2),
    "all 3 rounds, 8": (((-99, 99), (-99, 99), (7, 8)), 2),
}


def trial(rng, weak, gain, other, loss):
    """Per round: (lead per project in weak tests, other defects lost)."""
    tests = [[rng.betavariate(weak * 3, (1 - weak) * 3) for _ in range(n)] for n in WEAK]
    rest = [rng.betavariate(other * 3, (1 - other) * 3) for _ in range(OTHER)]
    return [([sum((rng.random() < min(.99, p + gain)) - (rng.random() < p) for p in ps) for ps in tests],
             sum((rng.random() < p) - (rng.random() < max(.01, p - loss)) for p in rest)) for _ in range(3)]


def decide(rounds, rule):
    """(won, rounds used)"""
    limits, may_lose = rule
    leads, lost = [0] * len(WEAK), 0
    for number, ((stop, win), (new, missed)) in enumerate(zip(limits, rounds), 1):
        leads = [a + b for a, b in zip(leads, new)]
        lost += missed
        broad = sum(v > 0 for v in leads) > sum(v < 0 for v in leads)
        if sum(leads) >= win:
            return broad and lost <= may_lose * number, number
        if sum(leads) <= stop:
            return False, number
    return False, 3


def run(case):
    rng = random.Random(SEED)
    trials = [trial(rng, *case) for _ in range(TRIALS)]
    return [(sum(w for w, _ in out) / TRIALS, sum(n for _, n in out) / TRIALS * 16)
            for out in ([decide(t, rule) for t in trials] for rule in RULES.values())]


if __name__ == "__main__":
    cases = [("equal", (.22, 0, .97, 0)), ("equal, both find 40% of weak tests", (.4, 0, .97, 0)), ("20 points more weak tests", (.22, .2, .97, 0)),
             ("30 points more", (.22, .3, .97, 0)), ("40 points more", (.22, .4, .97, 0)), ("50 points more", (.22, .5, .97, 0)),
             ("40 more, but 10 fewer of the rest", (.22, .4, .97, .1))]
    with Pool(4) as pool:
        table = pool.map(run, [c for _, c in cases])
    print("chance to win (runs needed on average)")
    print(f"{'version 2 finds':36}" + "".join(f"{n:>20}" for n in RULES))
    for (name, _), row in zip(cases, table):
        print(f"{name:36}" + "".join(f"{f'{won:.1%} ({runs:.0f})':>20}" for won, runs in row))

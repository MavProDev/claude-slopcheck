"""Error rates of the 2.0 release rule. Run: python3 -I audit/design/release_rule.py

Both versions meet the same defects, 3 runs each, and share each defect's difficulty (beta spread).
False alarms cluster: a version that gets something wrong about a project tends to repeat it in
all 3 runs there (gamma spread per version and project).
"""
import math
import random
from multiprocessing import Pool

DEFECTS, FALSE_CLAIMS, PROJECTS, RUNS = 36, 18, 8, 3
PROOFS, PROOF_BAR = 40, 0.80    # 40 proofs is a guess; the bar is a share
PART_PASS = 0.96                # each part must pass this often for equal versions
TRIALS, SEED = 6000, 20261224


def poisson(rng, mean):
    limit, k, p = math.exp(-mean), 0, rng.random()
    while p > limit:
        k, p = k + 1, p * rng.random()
    return k


def alarms(rng, mean):
    return sum(poisson(rng, mean * rng.gammavariate(2, 0.5) * RUNS) for _ in range(PROJECTS))


def simulate(base=.6, delta=0, alarm1=.5, alarm2=.5, proof=.95, held=.05):
    """One row per trial: hits lost, extra alarms, false claims called held, proof share met."""
    rng, rows = random.Random(SEED), []
    for _ in range(TRIALS):
        lost = 0
        for _ in range(DEFECTS):
            p = rng.betavariate(base * 3, (1 - base) * 3)
            q = min(.99, max(.01, p + delta))
            lost += sum((rng.random() < p) - (rng.random() < q) for _ in range(RUNS))
        good = sum(rng.random() < proof for _ in range(PROOFS))
        wrong = sum(rng.random() < held for _ in range(FALSE_CLAIMS * RUNS))
        rows.append((lost, alarms(rng, alarm2) - alarms(rng, alarm1), wrong, good >= PROOF_BAR * PROOFS))
    return rows


def pass_rate(rows, margins):
    return sum(all(v <= m for v, m in zip(r, margins)) and r[3] for r in rows) / len(rows)


def pick_margins(rows):
    """Smallest margin for each part that equal versions meet PART_PASS of the time."""
    return tuple(sorted(r[i] for r in rows)[math.ceil(PART_PASS * len(rows)) - 1] for i in range(3))


CASES = [
    ("equal", {}),
    ("version 2 finds 10 points more", dict(delta=.10)),
    ("version 2 finds 10 points fewer", dict(delta=-.10)),
    ("version 2 finds 20 points fewer", dict(delta=-.20)),
    ("same finds, twice the false alarms", dict(alarm2=1.0)),
    ("same finds, three times the false alarms", dict(alarm2=1.5)),
    ("same finds, 30% of proofs don't check out", dict(proof=.70)),
    ("same finds, 20% of false claims called held", dict(held=.20)),
    ("equal, but both find only 40%", dict(base=.4)),
    ("equal, but both raise 1 false alarm a run", dict(alarm1=1.0, alarm2=1.0)),
]


def run(case):
    return simulate(**case[1])


if __name__ == "__main__":
    with Pool(4) as pool:
        results = pool.map(run, CASES)
    margins = pick_margins(results[0])
    print(f"margins (fewer hits, extra false alarms, false claims called held): {margins}")
    for (name, _), rows in zip(CASES, results):
        print(f"{pass_rate(rows, margins):6.1%}  {name}")
    print(f"margins if both raise 1 false alarm a run: {pick_margins(results[-1])}")

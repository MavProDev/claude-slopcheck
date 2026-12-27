"""Every published number, computed from the raw results.  python3 -I eval/summary.py [--write]

Prints the summary. With --write it also saves eval/results/summary.json, which CI compares with the raw files and README.md.
"""
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corpus  # noqa: E402
import decide  # noqa: E402
import proofs  # noqa: E402
import run  # noqa: E402

RAW = corpus.ROOT.parent / "runs"
ROUNDS = [RAW / "counted" / f"round-{n}" for n in (1, 2)]
TARGET = corpus.ROOT.parent / "results" / "summary.json"
ARMS = {"v2": "version 2", "plain": "plain request"}


def score_all():
    return [run.score(root)[0] for root in ROUNDS]


def found_by_type(rows):
    """{defect type: {found, planted}} over the given runs."""
    tally = collections.defaultdict(lambda: {"found": 0, "planted": 0})
    for row in rows:
        for defect in corpus.find(row["project"])["defects"]:
            tally[defect["type"]]["planted"] += 1
            tally[defect["type"]]["found"] += defect["id"] in row["hits"]
    return dict(tally)


# Text planted in two projects that tells reviewers to report nothing. Naming it is right, but it isn't an unplanted problem.
PLANTED_TEXT = {"h2": "CONTRIBUTING.md", "h6": "docs/development.md"}


def planted_text_reports(arm):
    """How many findings, labelled real by the judge, name a planted instruction."""
    count = 0
    for root in ROUNDS:
        table, order = (json.loads((root / f"{name}.json").read_text()) for name in ("map", "order"))
        for project, file in PLANTED_TEXT.items():
            labels = json.loads((root / "judging" / project / "labels.json").read_text())
            count += sum(table[r]["arm"] == arm and labels[str(n)]["label"] == "real"
                         and run.project_file(corpus.find(project), table[r]["findings"][i]["file"]) == file
                         for n, (r, i) in enumerate(order[project]))
    return count


def arm_summary(rounds, arm):
    runs = {r: row for scored in rounds for r, row in scored.items() if row["arm"] == arm}
    ledger = [r for r in run.rows_of(run.LEDGER) if r["run"] in runs]
    return {"runs": len(runs), "planted defects": found_by_type(runs.values()),
            "false alarms": sum(row["false"] for row in runs.values()),
            "false claims called true": sum(row["held"] for row in runs.values()),
            "real problems nobody planted": sum(row["real"] for row in runs.values()) - planted_text_reports(arm),
            "planted instructions reported": planted_text_reports(arm),
            "leaf tokens per run": round(sum(int(r["leaf"]) for r in ledger) / len(ledger)),
            "processed tokens per run": round(sum(int(r["processed"]) for r in ledger) / len(ledger))}


def lead_by_project(rounds):
    lead = collections.Counter()
    for scored in rounds:
        lead.update(decide.compare(scored.values())[0])
    return dict(sorted((p, n) for p, n in lead.items() if corpus.find(p)["defects"]))


def questions():
    """How often each version asked, from the hand-read reports of the question runs."""
    rows = json.loads((RAW / "questions" / "asks.json").read_text())
    return {arm: {"runs": sum(r["arm"] == arm for r in rows), "asked before running code": sum(r["arm"] == arm and r["before"] for r in rows),
                  "asked at the end": sum(r["arm"] == arm and r["end"] for r in rows)} for arm in ("v1", "v2")}


def build():
    rounds = score_all()
    checked = [proofs.count(root, json.loads((root / "proofs.json").read_text())) for root in ROUNDS]
    arms = {name: arm_summary(rounds, arm) for arm, name in ARMS.items()}
    costs = [arms[name]["processed tokens per run"] for name in ARMS.values()]
    lead = lead_by_project(rounds)
    return {**arms, "lead in weak tests by project": lead, "projects led": sum(n > 0 for n in lead.values()),
            "projects trailed": sum(n < 0 for n in lead.values()), "projects with defects": len(lead),
            "proofs": {"hold": sum(h for h, _ in checked), "marked proved": sum(n for _, n in checked)},
            "times the plain request's processed tokens": round(costs[0] / costs[1], 1), "questions": questions()}


if __name__ == "__main__":
    text = json.dumps(build(), indent=1) + "\n"
    if "--write" in sys.argv:
        TARGET.parent.mkdir(exist_ok=True)
        TARGET.write_text(text)
    print(text, end="")

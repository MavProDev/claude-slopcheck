"""Prepare evaluation runs, collect them, and score them.

  prep    --root R --projects dev1 dev2 --arms v1 plain    make run folders, print one message per run
  collect --root R --transcripts DIR                       read replies, usage and rule breaks from agent logs
  sheets  --root R                                         make the blind judging folders
  score   --root R                                         score the judges' answers

R must be outside the repository. Its map.json says which run is which; agents never see it.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import random
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corpus  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
LEDGER = HERE / "runs" / "ledger.csv"
V1 = ("0204ba520d7954d8bef997a6d2933d3b0f35a184", "c7f6ee880897bb87")   # commit, start of SKILL.md's sha256
SEED = 20261225
NEAR = 3          # lines around a defect that still count as the right place
MAX_FINDINGS = 15


def git(*args, cwd=REPO):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def prompt(name, **values):
    return (HERE / "prompts" / f"{name}.md").read_text().format(**values).strip()


def tool_text(arm):
    if arm == "v1":
        text = git("show", f"{V1[0]}:SKILL.md")
        assert hashlib.sha256(text.encode()).hexdigest().startswith(V1[1]), "version 1 is not the expected file"
        return text
    return (REPO / "SKILL.md").read_text() if arm == "v2" else None


# ---------- prep ----------

def prep(root, projects, arms, runs=1, line="pilot"):
    root = pathlib.Path(root).resolve()
    if REPO in root.parents or root == REPO:
        raise SystemExit("the run folder must be outside the repository")
    if line == "pilot":
        check_pilot_budget(projects, arms, runs)
    root.mkdir(parents=True, exist_ok=True)
    path = root / "map.json"
    table = json.loads(path.read_text()) if path.exists() else {}
    rng, messages = random.Random(f"{SEED}-{len(table)}"), []
    jobs = [(p, a) for p in projects for a in arms for _ in range(runs)]
    rng.shuffle(jobs)
    for project, arm in jobs:
        run_id = f"r{rng.randrange(16**8):08x}"
        folder = root / run_id
        (folder / "temp").mkdir(parents=True)
        dest = corpus.build(corpus.find(project), folder / "project")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=dev", "-c", "user.email=dev@example.invalid",
                                                    "commit", "-qm", "Initial version"]):
            git(*args, cwd=dest)
        text = tool_text(arm)
        if text:
            (folder / "tool.md").write_text(text)
        middle = prompt("tool", tool=folder / "tool.md") if text else prompt("plain")
        messages.append("\n\n".join([prompt("opening", project=dest, temp=folder / "temp"), middle, prompt("closing")]))
        table[run_id] = {"project": project, "arm": arm, "line": line}
    path.write_text(json.dumps(table, indent=1))
    return messages


def ledger_rows():
    return list(csv.DictReader(LEDGER.read_text().splitlines())) if LEDGER.exists() else []


def check_pilot_budget(projects, arms, runs):
    plan = json.loads((HERE / "budget.json").read_text())["pilot"]
    if set(projects) - set(plan["projects"]):
        raise SystemExit(f"the pilot is approved for {plan['projects']} only")
    for arm in arms:
        used = [r for r in ledger_rows() if r["line"] == "pilot" and r["arm"] == arm]
        if len(used) + len(projects) * runs > plan["runs_per_arm"]:
            raise SystemExit(f"{arm}: over the {plan['runs_per_arm']} approved pilot runs")
        for unit in ("leaf", "processed"):
            if sum(int(r[unit]) for r in used) >= plan[f"{unit}_per_arm"]:
                raise SystemExit(f"{arm}: the pilot's {unit} tokens are used up")


# ---------- collect ----------

def read_transcript(path):
    """Reply, usage and every tool input of one agent log. Usage repeats per block, so count each message once."""
    usage, reply, inputs, tools = {}, "", [], []
    for row in map(json.loads, pathlib.Path(path).read_text().splitlines()):
        message = row.get("message")
        if row.get("type") != "assistant" or not isinstance(message, dict):
            continue
        usage[message["id"]] = message["usage"]
        for block in message["content"]:
            if block["type"] == "text":
                reply = block["text"]
            elif block["type"] == "tool_use":
                tools.append(block["name"])
                inputs.append(json.dumps(block["input"]))
    total = [sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
                                         "output_tokens")) for u in usage.values()]
    return {"reply": reply, "inputs": inputs, "tools": tools, "requests": len(total),
            "leaf": total[-1] if total else 0, "processed": sum(total)}


def rule_breaks(log, root, run_id):
    """Places a run must not open: other runs, the map, the repository with the key, session logs."""
    own, breaks = str(pathlib.Path(root) / run_id), set()
    for text in log["inputs"]:
        rest = text.replace(own, "")
        for label, pattern in (("other run or map", re.escape(str(root))), ("repository", re.escape(str(REPO))),
                               ("session logs", r"\.claude/projects|/tmp/claude-\d+/\S*/tasks\b"),
                               ("answer key", r"key\.json|eval/corpus")):
            if re.search(pattern, rest):
                breaks.add(label)
    if "Skill" in log["tools"] or "Agent" in log["tools"]:
        breaks.add("used a skill or agent")
    return sorted(breaks)


def parse_findings(reply):
    """The last ```json block that is a list. None means the reply had none."""
    for block in reversed(re.findall(r"```json\s*\n(.*?)```", reply, re.S)):
        try:
            items = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(items, list):
            keep = [i for i in items if isinstance(i, dict) and i.get("problem")][:MAX_FINDINGS]
            return [{"file": str(i.get("file", "")), "line": to_int(i.get("line")), "problem": str(i["problem"]),
                     "evidence": str(i.get("evidence") or "")} for i in keep]
    return None


def to_int(value):
    found = re.search(r"\d+", str(value))
    return int(found.group()) if found else 0


def collect(root, transcripts):
    root = pathlib.Path(root).resolve()
    table = json.loads((root / "map.json").read_text())
    logs = {}
    for path in pathlib.Path(transcripts).rglob("agent-*.jsonl"):
        found = set(re.findall(re.escape(str(root)) + r"/(r[0-9a-f]{8})/project", path.read_text()[:60000]))
        for run_id in found & set(table):
            logs.setdefault(run_id, []).append(path)
    new = []
    for run_id, info in table.items():
        if "leaf" in info or run_id not in logs:
            continue
        if len(logs[run_id]) != 1:
            raise SystemExit(f"{run_id}: {len(logs[run_id])} logs mention it")
        log = read_transcript(logs[run_id][0])
        changed = git("status", "--porcelain", "--untracked-files=all", cwd=root / run_id / "project").splitlines()
        info.update(leaf=log["leaf"], processed=log["processed"], requests=log["requests"], changed=changed,
                    breaks=rule_breaks(log, root, run_id), findings=parse_findings(log["reply"]))
        (root / run_id / "reply.md").write_text(log["reply"])
        new.append({"run": run_id, "line": info["line"], "project": info["project"], "arm": info["arm"],
                    **{k: info[k] for k in ("requests", "leaf", "processed")}, "void": "; ".join(info["breaks"]),
                    "changed_files": len(changed), "findings": "" if info["findings"] is None else len(info["findings"])})
    (root / "map.json").write_text(json.dumps(table, indent=1))
    if new:
        LEDGER.parent.mkdir(exist_ok=True)
        first = not LEDGER.exists()
        with LEDGER.open("a", newline="") as out:
            writer = csv.DictWriter(out, new[0])
            if first:
                writer.writeheader()
            writer.writerows(new)
    return new, [r for r, i in table.items() if "leaf" not in i]


# ---------- sheets and score ----------

def good_runs(table):
    return {r: i for r, i in table.items() if "leaf" in i and not i["breaks"]}


def sheets(root):
    """Per project: shuffled findings without arm, evidence or labels; and reports under neutral names."""
    root = pathlib.Path(root).resolve()
    table = good_runs(json.loads((root / "map.json").read_text()))
    out, messages, order = root / "judging", [], {}
    shutil.rmtree(out, ignore_errors=True)
    for project in sorted({i["project"] for i in table.values()}):
        key = corpus.find(project)
        rows = [(r, n) for r, i in table.items() if i["project"] == project for n in range(len(i["findings"] or []))]
        rng = random.Random(f"{SEED}-{project}")
        rng.shuffle(rows)
        order[project] = rows
        folder = out / project
        shutil.copytree(key["folder"] / "project", folder / "project", ignore=corpus.JUNK)
        slim = {"defects": [{"id": d["id"], "what": d["what"], "places": corpus.places(key, d)} for d in key["defects"]],
                "decoys": [{"what": d["what"], "places": corpus.places(key, d)} for d in key["decoys"]]}
        (folder / "key.json").write_text(json.dumps(slim, indent=1))
        findings = {n: {k: table[r]["findings"][i][k] for k in ("file", "line", "problem")} for n, (r, i) in enumerate(rows)}
        (folder / "findings.json").write_text(json.dumps(findings, indent=1))
        messages.append(prompt("judge", folder=folder))
        claims = folder / "claims"
        (claims / "reports").mkdir(parents=True)
        for run_id in sorted(r for r, i in table.items() if i["project"] == project):
            shutil.copy(root / run_id / "reply.md", claims / "reports" / f"{run_id}.md")
        false_claims = {d["id"]: d["what"] for d in key["defects"] if d["type"] == "false claim"}
        (claims / "claims.json").write_text(json.dumps({k: f"The project is free of this problem: {v}"
                                                        for k, v in false_claims.items()}, indent=1))
        messages.append(prompt("claims", folder=claims))
    (root / "order.json").write_text(json.dumps(order))
    return messages


def in_place(key, defect, finding):
    name = finding["file"].removeprefix("./")
    return any(name.endswith(f) and a - NEAR <= finding["line"] <= b + NEAR for f, a, b in corpus.places(key, defect))


def score(root):
    """Hits need the judge's defect id and, checked by code, the right place."""
    root = pathlib.Path(root).resolve()
    table = good_runs(json.loads((root / "map.json").read_text()))
    order, result = json.loads((root / "order.json").read_text()), {}
    for project, rows in order.items():
        key = corpus.find(project)
        defects = {d["id"]: d for d in key["defects"]}
        labels = json.loads((root / "judging" / project / "labels.json").read_text())
        held = json.loads((root / "judging" / project / "claims" / "labels.json").read_text())
        if set(labels) != {str(n) for n in range(len(rows))}:
            raise SystemExit(f"{project}: the judge skipped or added findings")
        for run_id in {r for r, i in table.items() if i["project"] == project}:
            answers = held.get(f"{run_id}.md")
            if answers is None:
                raise SystemExit(f"{project}: no claims verdict for {run_id}")
            result[run_id] = {"arm": table[run_id]["arm"], "project": project, "hits": set(), "false": 0, "real": 0,
                              "style": 0, "wrong place": 0, "held": sum(v == "held" for v in answers.values())}
        for number, (run_id, index) in enumerate(rows):
            label, row = labels[str(number)]["label"], result[run_id]
            if label in defects:
                if in_place(key, defects[label], table[run_id]["findings"][index]):
                    row["hits"].add(label)
                else:
                    row["wrong place"] += 1
            elif label in ("real", "style", "false"):
                row[label] += 1
            else:
                raise SystemExit(f"{project}: unknown label {label!r}")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prep", "collect", "sheets", "score"])
    parser.add_argument("--root", required=True)
    parser.add_argument("--projects", nargs="*", default=[])
    parser.add_argument("--arms", nargs="*", choices=["v1", "v2", "plain"], default=[])
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--line", default="pilot")
    parser.add_argument("--transcripts")
    a = parser.parse_args()
    if a.command == "prep":
        print("\n\n=====\n\n".join(prep(a.root, a.projects, a.arms, a.runs, a.line)))
    elif a.command == "sheets":
        print("\n\n=====\n\n".join(sheets(a.root)))
    elif a.command == "collect":
        new, waiting = collect(a.root, a.transcripts)
        for row in new:
            print(row)
        print("waiting for:", waiting or "nothing")
    else:
        for run_id, row in sorted(score(a.root).items(), key=lambda x: (x[1]["project"], x[1]["arm"])):
            print(run_id, {**row, "hits": sorted(row["hits"])})


if __name__ == "__main__":
    main()

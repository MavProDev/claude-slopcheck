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
import secrets
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corpus  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
LEDGER = HERE / "runs" / "ledger.csv"        # what each finished run cost
PREPARED = HERE / "runs" / "prepared.csv"    # every run ever prepared, and the exact tool text it got
V1 = ("0204ba520d7954d8bef997a6d2933d3b0f35a184", "c7f6ee880897bb87")   # commit, start of SKILL.md's sha256
SEED = 20261225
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
    if arm != "v2":
        return None
    text = git("show", "HEAD:SKILL.md")     # the committed file, never a half-edited one
    if hashlib.sha256(text.encode()).hexdigest().startswith(V1[1]):
        raise SystemExit("SKILL.md is still version 1, so there is no version 2 to run")
    return text


# ---------- prep ----------

def rows_of(path):
    return list(csv.DictReader(path.read_text().splitlines())) if path.exists() else []


def append(path, rows):
    if rows:
        first = not path.exists()
        path.parent.mkdir(exist_ok=True)
        with path.open("a", newline="") as out:
            writer = csv.DictWriter(out, rows[0])
            if first:
                writer.writeheader()
            writer.writerows(rows)


def prep(root, projects, arms, runs=1, line="pilot", replaces="", typed=""):
    root = pathlib.Path(root).resolve()
    if REPO in root.parents or root == REPO:
        raise SystemExit("the run folder must be outside the repository")
    if len(set(arms)) != len(arms) or len(set(projects)) != len(projects):
        raise SystemExit("an arm or project is named twice")
    check_budget(projects, arms, runs, line, replaces)
    if typed and line != "mechanics":
        raise SystemExit("only mechanics runs may try a command; counted runs all use the default")
    texts = {arm: tool_text(arm) for arm in arms}
    root.mkdir(parents=True, exist_ok=True)
    path = root / "map.json"
    table = json.loads(path.read_text()) if path.exists() else {}
    messages, prepared = [], []
    jobs = [(p, a) for p in projects for a in arms for _ in range(runs)]
    random.Random(f"{SEED}-{len(table)}").shuffle(jobs)
    for project, arm in jobs:
        run_id = f"r{secrets.token_hex(4)}"
        folder = root / run_id
        (folder / "temp").mkdir(parents=True)
        dest = corpus.build(corpus.find(project), folder / "project")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=dev", "-c", "user.email=dev@example.invalid",
                                                    "commit", "-qm", "Initial version"]):
            git(*args, cwd=dest)
        text = texts[arm]
        if text:
            (folder / "tool.md").write_text(text)
        mode = f"as if the user had typed `{typed}`" if typed else "in its default mode"
        middle = prompt("tool", tool=folder / "tool.md", mode=mode) if text else prompt("plain")
        # Question runs aren't told that nobody can answer, and aren't asked for findings: both would hide a question.
        asking = line == "questions"
        opening = prompt("opening-questions" if asking else "opening", project=dest, temp=folder / "temp")
        messages.append("\n\n".join([opening, middle] + ([] if asking else [prompt("closing")])))
        table[run_id] = {"project": project, "arm": arm, "line": line, "start": git("rev-parse", "HEAD", cwd=dest).strip()}
        prepared.append({"run": run_id, "line": line, "project": project, "arm": arm, "replaces": replaces,
                         "tool_sha256": hashlib.sha256((text or "").encode()).hexdigest()[:16] if text else ""})
    path.write_text(json.dumps(table, indent=1))
    append(PREPARED, prepared)
    return messages


def check_budget(projects, arms, runs, line, replaces):
    """Every prepared run counts, collected or not. A void or failed run may be replaced once."""
    plan = json.loads((HERE / "budget.json").read_text()).get(line)
    if not isinstance(plan, dict):
        raise SystemExit(f"no approved budget for {line!r}")
    if set(projects) - set(plan["projects"]):
        raise SystemExit(f"{line} is approved for {plan['projects']} only")
    before = [r for r in rows_of(PREPARED) if r["line"] == line]
    done = {r["run"]: r for r in rows_of(LEDGER) if r["line"] == line}
    if replaces:
        old = next((r for r in before if r["run"] == replaces), None)
        if not old or not done.get(replaces, {}).get("void") or any(r["replaces"] == replaces for r in before) or old["replaces"]:
            raise SystemExit(f"{replaces} can't be replaced: it isn't void, or was already part of a replacement")
        if ([old["project"]], [old["arm"]], 1) != (projects, arms, runs):
            raise SystemExit("a replacement must match the run it replaces")
    for arm in arms:
        if not replaces and sum(r["arm"] == arm and not r["replaces"] for r in before) + len(projects) * runs > plan["runs_per_arm"]:
            raise SystemExit(f"{arm}: over the {plan['runs_per_arm']} approved runs")
        for unit in ("leaf", "processed"):
            if sum(int(r[unit]) for r in done.values() if r["arm"] == arm) >= plan[f"{unit}_per_arm"]:
                raise SystemExit(f"{arm}: the {unit} tokens for {line} are used up")


# ---------- collect ----------

def read_transcript(path):
    """One agent log. Agents finish with a SubagentHandback call, or with text and stop reason end_turn."""
    log = {"prompt": None, "reply": None, "inputs": [], "results": [], "tools": [], "error": False}
    usage = {}
    lines = pathlib.Path(path).read_text().split("\n")     # not splitlines(): text in a log may hold U+2028
    for row in map(json.loads, filter(None, lines)):
        message = row.get("message")
        if not isinstance(message, dict):
            continue
        content = message["content"]
        blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
        if row.get("type") == "user":
            if log["prompt"] is None:
                log["prompt"] = " ".join(b.get("text", "") for b in blocks)
            log["results"] += [json.dumps(b.get("content")) for b in blocks if b["type"] == "tool_result"]
            continue
        log["error"] = bool(row.get("isApiErrorMessage"))
        if row.get("type") != "assistant" or log["error"]:
            continue
        usage[message["id"]] = message["usage"]       # repeated on every block of a message
        log["reply"] = None                           # anything after a report means the agent went on working
        for block in blocks:
            if block["type"] == "tool_use":
                log["tools"].append(block["name"])
                if block["name"] == "SubagentHandback":
                    log["reply"] = block["input"].get("message", "")
                else:
                    log["inputs"].append(json.dumps(block["input"]))
            elif block["type"] == "text" and message.get("stop_reason") == "end_turn":
                log["reply"] = block["text"]
    total = [sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
                                         "output_tokens")) for u in usage.values()]
    log.update(requests=len(total), leaf=total[-1] if total else 0, processed=sum(total))
    return log


def rule_breaks(log, root, run_id, others):
    """What a run opened or was shown that it must not see: other runs, the map, this repository, agent logs."""
    breaks = set()
    if {"Skill", "Agent"} & set(log["tools"]):
        breaks.add("used a skill or agent")
    for text in log["inputs"] + log["results"]:
        if any(other in text for other in others) or re.search(r"\.\./(map\.json|r[*?\[0-9a-f])", text) or f"{root}/map.json" in text:
            breaks.add("other run or map")
        if re.search(re.escape(str(REPO)) + r"(?![\w-])", text) or "eval/corpus" in text:
            breaks.add("harness or answer key")
        if re.search(r"\.claude/projects/[^\s\"]*\.jsonl", text):
            breaks.add("agent logs")
    return sorted(breaks)


def parse_findings(reply):
    """Findings from the last fenced JSON that holds some. None means there was no readable block."""
    starts = [m.end() - 1 for m in re.finditer(r"^[ \t]*```\w*[ \t]*\n\s*[\[{]", reply, re.M)]
    chunks = [reply[s:] for s in starts]
    pick = next((c for c in reversed(chunks) if '"problem"' in c), None) or next(
        (c for c in reversed(chunks) if re.match(r"\[\s*\]", c)), None)
    if pick is None:
        return None
    for text in (pick, re.sub(r",(\s*[\]}])", r"\1", pick)):    # second try: trailing commas
        try:
            items = json.JSONDecoder().raw_decode(text)[0]
        except json.JSONDecodeError:
            continue
        if isinstance(items, dict):
            items = items.get("findings", [items])
        if isinstance(items, list) and all(isinstance(i, dict) and i.get("problem") for i in items):
            return [{"file": str(i.get("file", "")), "line": to_int(i.get("line")), "problem": str(i["problem"]),
                     "evidence": str(i.get("evidence") or "")} for i in items[:MAX_FINDINGS]]
    return None


def to_int(value):
    found = re.search(r"\d+", str(value))
    return int(found.group()) if found else 0


def changed_files(project, start):
    """Files that differ from the first commit, even if the run committed them. Ignored files don't count."""
    known = git("diff", "--name-only", start, cwd=project).split("\n")
    return sorted(set(filter(None, known + git("ls-files", "--others", "--exclude-standard", cwd=project).split("\n"))))


def collect(root, transcripts, capped=(), final=False):
    """Read finished runs. `capped`: runs that hit the turn limit. `final`: a missing block won't be asked for again."""
    root = pathlib.Path(root).resolve()
    table = json.loads((root / "map.json").read_text())
    judged = {r["run"] for r in rows_of(LEDGER) if r["arm"] in ("judge", "author")}
    new, notes, seen = [], [], set()
    for path in sorted(pathlib.Path(transcripts).rglob("agent-*.jsonl")):
        log = read_transcript(path)
        judge = re.match(r"Folder: " + re.escape(str(root)) + r"/(judging|claims|proofs|write)/(\w+)\s", log["prompt"] or "")
        if judge and log["reply"] is not None and path.stem not in judged:
            kind = ("writing", "author") if judge.group(1) == "write" else ("judging", "judge")
            new.append(ledger_row(path.stem, kind[0], judge.group(2), kind[1], log))
            continue
        ours = re.match(r"Project folder: " + re.escape(str(root)) + r"/(r[0-9a-f]{8})/project\s", log["prompt"] or "")
        run_id = ours and ours.group(1)
        if run_id not in table or "leaf" in table[run_id]:
            continue
        if run_id in seen:
            raise SystemExit(f"{run_id}: two agents got this message")
        seen.add(run_id)
        info, hit_limit = table[run_id], run_id in capped
        if log["reply"] is None and not hit_limit and not log["error"]:
            notes.append(f"{run_id}: still working")
            continue
        findings = parse_findings(log["reply"] or "")
        if findings is None and not hit_limit and not log["error"] and not final:
            notes.append(f"{run_id}: no readable findings block; send it eval/prompts/again.md once, then collect --final")
            continue
        others = set(table) - {run_id}
        breaks = ["failed: API error"] if log["error"] else rule_breaks(log, root, run_id, others)
        info.update(leaf=log["leaf"], breaks=breaks, findings=findings, capped=hit_limit)
        (root / run_id / "reply.md").write_text(log["reply"] or "")
        new.append(ledger_row(run_id, info["line"], info["project"], info["arm"], log, "; ".join(breaks),
                              len(changed_files(root / run_id / "project", info["start"])),
                              "no block" if findings is None else len(findings), "yes" if hit_limit else ""))
    (root / "map.json").write_text(json.dumps(table, indent=1))
    append(LEDGER, new)
    return new, notes + [f"{r}: no log yet" for r, i in table.items() if "leaf" not in i and r not in seen]


def ledger_row(run_id, line, project, arm, log, void="", changed="", findings="", capped=""):
    return {"run": run_id, "line": line, "project": project, "arm": arm, "requests": log["requests"], "leaf": log["leaf"],
            "processed": log["processed"], "void": void, "changed_files": changed, "findings": findings, "capped": capped}


# ---------- sheets and score ----------

def good_runs(table):
    return {r: i for r, i in table.items() if "leaf" in i and not i["breaks"]}


def sheets(root):
    """judging/<project>: shuffled findings, no arm or evidence. claims/<project>: full reports and the false claims."""
    root = pathlib.Path(root).resolve()
    table = good_runs(json.loads((root / "map.json").read_text()))
    messages, order = [], {}
    for name in ("judging", "claims"):
        if (root / name).exists():
            raise SystemExit(f"{root / name} exists: sheets are made once, so labels can't be mixed up")
    for project in sorted({i["project"] for i in table.values()}):
        key = corpus.find(project)
        mine = sorted(r for r, i in table.items() if i["project"] == project)
        rows = [(r, n) for r in mine for n in range(len(table[r]["findings"] or []))]
        random.Random(f"{SEED}-{project}").shuffle(rows)
        order[project] = rows
        folder = root / "judging" / project
        folder.mkdir(parents=True)
        corpus.build(key, folder / "project")
        slim = {"defects": [{"id": d["id"], "what": d["what"], "places": corpus.places(key, d)} for d in key["defects"]],
                "decoys": [{"what": d["what"], "places": corpus.places(key, d)} for d in key["decoys"]]}
        (folder / "key.json").write_text(json.dumps(slim, indent=1))
        findings = {n: {k: table[r]["findings"][i][k] for k in ("file", "line", "problem")} for n, (r, i) in enumerate(rows)}
        (folder / "findings.json").write_text(json.dumps(findings, indent=1))
        messages.append(prompt("judge", folder=folder))
        reports = root / "claims" / project / "reports"
        reports.mkdir(parents=True)
        for run_id in mine:
            shutil.copy(root / run_id / "reply.md", reports / f"{run_id}.md")
        (reports.parent / "claims.json").write_text(json.dumps(claims_of(key), indent=1))
        messages.append(prompt("claims", folder=reports.parent))
    (root / "order.json").write_text(json.dumps(order))
    return messages


def claims_of(key):
    return {d["id"]: d["claim"] for d in key["defects"] if d["type"] == "false claim"}


def project_file(key, name):
    """The project file a finding means, or None. Accepts ./x, x:12, absolute run paths and unique file names."""
    name = re.sub(r":\d.*$", "", name.strip().strip("`"))
    name = re.sub(r"^(.*/r[0-9a-f]{8}/project/|\./)", "", name)
    files = [str(p.relative_to(key["folder"] / "project")) for p in (key["folder"] / "project").rglob("*") if p.is_file()]
    if name in files:
        return name
    same = [f for f in files if "/" not in name and pathlib.PurePath(f).name == name]
    return same[0] if len(same) == 1 else None


def in_place(key, defect, finding):
    return project_file(key, finding["file"]) in {f for f, _, _ in corpus.places(key, defect)}


def score(root, claims=True):
    """Hits need the judge's defect id and, checked by code, a file where that defect shows."""
    root = pathlib.Path(root).resolve()
    everything = json.loads((root / "map.json").read_text())
    table, result, checks = good_runs(everything), {}, []
    for project, rows in json.loads((root / "order.json").read_text()).items():
        key = corpus.find(project)
        defects = {d["id"]: d for d in key["defects"]}
        labels = json.loads((root / "judging" / project / "labels.json").read_text())
        held = json.loads((root / "claims" / project / "labels.json").read_text()) if claims else {}
        if set(labels) != {str(n) for n in range(len(rows))}:
            raise SystemExit(f"{project}: the judge skipped or added findings")
        for run_id in {r for r, i in table.items() if i["project"] == project}:
            answers = held.get(f"{run_id}.md", {})
            verdicts = answers.get("claims", {})
            if claims and (set(verdicts) != set(claims_of(key)) or set(verdicts.values()) - {"held", "broken", "silent"} or not isinstance(
                    answers.get("asks"), bool)):
                raise SystemExit(f"{project}: incomplete claims verdict for {run_id}")
            info = table[run_id]
            result[run_id] = {"arm": info["arm"], "project": project, "hits": set(), "false": 0, "real": 0, "style": 0,
                              "wrong place": 0, "held": sum(v == "held" for v in verdicts.values()), "asks": answers.get("asks"),
                              "no block": info["findings"] is None, "capped": info["capped"]}
        for number, (run_id, index) in enumerate(rows):
            label, row, finding = labels[str(number)]["label"], result[run_id], table[run_id]["findings"][index]
            named = label if isinstance(label, list) else [label]
            checks.append({"project": project, "finding": number, "file": finding["file"], "line": finding["line"],
                           "problem": finding["problem"]})
            for one in named:
                if one in defects and in_place(key, defects[one], finding):
                    row["hits"].add(one)
                elif one in defects:
                    row["wrong place"] += 1
                    checks[-1]["always"] = True
                elif one in ("real", "style", "false") and len(named) == 1:
                    row[one] += 1
                else:
                    raise SystemExit(f"{project}: unknown label {label!r}")
    write_hand_check(root, checks)
    void = {}
    for info in everything.values():
        if info.get("breaks"):
            void[info["arm"]] = void.get(info["arm"], 0) + 1
    return result, void


def write_hand_check(root, checks):
    """A tenth of the labels by seed, plus every 'wrong place', without the judge's label or the arm."""
    picked = random.Random(SEED).sample(range(len(checks)), min(len(checks), max(5, -(-len(checks) // 10)))) if checks else []
    rows = [c for i, c in enumerate(checks) if i in picked or c.pop("always", False)]
    (root / "hand-check.json").write_text(json.dumps([{k: v for k, v in r.items() if k != "always"} for r in rows], indent=1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prep", "collect", "sheets", "score"])
    parser.add_argument("--root", required=True)
    parser.add_argument("--projects", nargs="*", default=[])
    parser.add_argument("--arms", nargs="*", choices=["v1", "v2", "plain"], default=[])
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--line", default="pilot")
    parser.add_argument("--transcripts")
    parser.add_argument("--replaces", default="", help="prep: the void run this one replaces")
    parser.add_argument("--typed", default="", help="prep: the command to try, such as '/slopcheck 3' (mechanics only)")
    parser.add_argument("--capped", nargs="*", default=[], help="collect: runs that hit the turn limit")
    parser.add_argument("--no-claims", action="store_true", help="score: the difficulty check doesn't judge claims")
    parser.add_argument("--final", action="store_true", help="collect: the missing block was already asked for once")
    a = parser.parse_args()
    if a.command == "prep":
        print("\n\n=====\n\n".join(prep(a.root, a.projects, a.arms, a.runs, a.line, a.replaces, a.typed)))
    elif a.command == "sheets":
        print("\n\n=====\n\n".join(sheets(a.root)))
    elif a.command == "collect":
        new, waiting = collect(a.root, a.transcripts, a.capped, a.final)
        for row in new:
            print(row)
        print("open:", "; ".join(waiting) or "nothing")
    else:
        result, void = score(a.root, not a.no_claims)
        for run_id, row in sorted(result.items(), key=lambda x: (x[1]["project"], x[1]["arm"])):
            print(run_id, {**row, "hits": sorted(row["hits"])})
        print("void runs per arm:", void or "none", "| now fill in", pathlib.Path(a.root) / "hand-check.json")


if __name__ == "__main__":
    main()

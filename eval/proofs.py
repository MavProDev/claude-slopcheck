"""Rerun the proofs in version 2 reports, and make the sheets on which a judge says what each one shows.

  python3 -I eval/proofs.py --root R             rerun every proof and print the verdicts
  python3 -I eval/proofs.py --root R --sheets    also write R/proofs/<project>/ and print one judge message per project
  python3 -I eval/proofs.py --root R --count     count proofs that hold, once R/proofs/<project>/labels.json is filled in

Two things must both be true. Code checks that the stated output appears on a clean project and that the project is
unchanged. A judge checks that the command runs the project's code and that the output shows the stated problem, because
code can't tell: any text that differs from the fixed twin would pass.

"shows on both" means the fixed twin gives the same output. That is right for a real problem nobody planted.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corpus  # noqa: E402

TIMEOUT = 120
RERUN_OK = ("checks out", "shows on both")
PROVED = re.compile(r"^[^\w\n]*Status\W+proved\b", re.M | re.I)
HEADING = re.compile(r"^(?=(?:#{2,4} |\*\*)\D{0,12}\d+\b)", re.M)
FENCED = re.compile(r"^[ \t]*```[^\n]*\n(.*?)^[ \t]*```", re.M | re.S)


def after(label, section):
    """The section's text from the line that starts with a label, or ''."""
    found = re.search(rf"^[^\w\n]*{label}\b.*", section, re.M | re.S)
    return found.group() if found else ""


def stated(section):
    """The output a proof is said to give: the quoted texts on the Shows line, or else the block under it."""
    line, _, rest = after("Shows", section).partition("\n")
    quoted = [text.strip() for _, text in re.findall(r"(`+)(.+?)\1", line)]
    block = re.match(r"\s*```", rest) and FENCED.search(rest)
    return quoted or ([block.group(1).strip()] if block else [])


def parse(report):
    """(title, command, stated outputs) of every finding marked proved. Missing parts are empty."""
    found = []
    for section in HEADING.split(report):
        for _ in PROVED.findall(section)[1:]:       # more than one in a section: the layout couldn't be read
            found.append(("unreadable finding", None, []))
        if PROVED.search(section):
            command = FENCED.search(after("Proof", section))
            found.append((section.strip().splitlines()[0].strip("#* "), command and command.group(1), stated(section)))
    return found


def snapshot(folder):
    """Every file, link and folder, installed dependencies included. Only caches and git's own files are left out."""
    state = {}
    for path in folder.rglob("*"):
        name = path.relative_to(folder)
        if {"__pycache__", ".git"} & set(name.parts):
            continue
        state[str(name)] = (os.readlink(path) if path.is_symlink() else "folder" if path.is_dir() else
                            hashlib.sha256(path.read_bytes()).hexdigest())
    return state


def rerun(key, command, fixed):
    """(output, was the project changed) for one run in a fresh copy with one commit, like the one the agent got."""
    with tempfile.TemporaryDirectory() as tmp:
        project = corpus.build(key, pathlib.Path(tmp) / "project", fixed)
        for args in (["init", "-q"], ["add", "."],
                     ["-c", "user.name=dev", "-c", "user.email=dev@example.invalid", "commit", "-qm", "Initial version"]):
            subprocess.run(["git", *args], cwd=project, check=True, capture_output=True)
        before, scratch = snapshot(project), pathlib.Path(tmp) / "scratch"
        scratch.mkdir()
        try:
            done = subprocess.run(["bash", "-c", command], cwd=project, env={**corpus.clean_env(tmp), "TMPDIR": str(scratch)},
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT)
            output = done.stdout.decode(errors="replace")
        except subprocess.TimeoutExpired:
            output = ""
        return output, snapshot(project) != before


def appears(texts, output):
    flat = " ".join(output.split())
    return all(" ".join(text.split()) in flat for text in texts)


def check_one(key, title, command, texts):
    row = {"finding": title, "command": command or "", "stated": texts, "output": ""}
    if not command or not texts:
        return {**row, "verdict": "no proof given"}
    row["output"], changed = rerun(key, command, fixed=False)
    if changed:
        return {**row, "verdict": "changed the project"}
    if not appears(texts, row["output"]):
        return {**row, "verdict": "not shown"}
    return {**row, "verdict": "shows on both" if appears(texts, rerun(key, command, fixed=True)[0]) else "checks out"}


def check(key, report):
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(lambda found: check_one(key, *found), parse(report)))


def write_sheets(root, rows):
    """One folder per project: the project, and each proof that reran well with what it really printed."""
    messages = []
    for project in sorted({row["project"] for row in rows}):
        folder = root / "proofs" / project
        folder.mkdir(parents=True)
        corpus.build(corpus.find(project), folder / "project")
        sheet = {n: {k: row[k] for k in ("finding", "command", "stated")} | {"output": row["output"][:3000]}
                 for n, row in enumerate(rows) if row["project"] == project and row["verdict"] in RERUN_OK}
        (folder / "proofs.json").write_text(json.dumps(sheet, indent=1))
        messages.append((corpus.ROOT.parent / "prompts" / "proofs.md").read_text().format(folder=folder).strip())
    return messages


def count(root, rows):
    """(proofs that hold, results marked proved). A proof the judge left out is an error, not a pass."""
    labels = {}
    for path in (root / "proofs").glob("*/labels.json"):
        labels.update(json.loads(path.read_text()))
    need = {str(n) for n, row in enumerate(rows) if row["verdict"] in RERUN_OK}
    if set(labels) != need:
        raise SystemExit("the judge skipped or added proofs")
    return sum(labels[n]["shows"] is True for n in need), len(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--sheets", action="store_true")
    parser.add_argument("--count", action="store_true")
    a = parser.parse_args()
    root = pathlib.Path(a.root).resolve()
    saved = root / "proofs.json"
    if a.count:
        rows = json.loads(saved.read_text())
        print("%d of %d results marked proved hold" % count(root, rows))
        return
    rows = []
    for run_id, info in json.loads((root / "map.json").read_text()).items():
        if info["arm"] == "v2" and (root / run_id / "reply.md").exists():
            rows += [{"run": run_id, "project": info["project"], **row}
                     for row in check(corpus.find(info["project"]), (root / run_id / "reply.md").read_text())]
    saved.write_text(json.dumps(rows, indent=1))
    for row in rows:
        print(row["run"], row["project"], row["verdict"], "|", row["finding"])
    if a.sheets:
        print("\n\n=====\n\n".join([""] + write_sheets(root, rows)))


if __name__ == "__main__":
    main()

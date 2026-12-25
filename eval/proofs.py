"""Rerun the proofs in version 2 reports.  python3 -I eval/proofs.py --root R

A proof checks out if its stated output appears on a clean project, not on the fixed twin, and the project is unchanged.
"shows on both" needs a person: right for a real problem nobody planted (the twin has it too), wrong for anything else.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corpus  # noqa: E402

TIMEOUT = 120


def parse(report):
    """(title, command, stated outputs) of every finding marked proved. Missing parts are empty."""
    found = []
    for section in re.split(r"^(?=#{2,4} \d+[.)] )", report, flags=re.M)[1:]:
        if not re.search(r"^\W*Status\W+proved\b", section, re.M | re.I):
            continue
        command = re.search(r"^[ \t]*```(?:sh|bash|shell|console)?[ \t]*\n(.*?)^[ \t]*```", section, re.M | re.S)
        line = re.search(r"^\W*Shows\b(.*)", section, re.M)
        shows = [text.strip() for _, text in re.findall(r"(`+)(.+?)\1", line.group(1))] if line else []
        found.append((section.splitlines()[0].lstrip("# "), command and command.group(1), shows))
    return found


def snapshot(folder):
    """Every file git would see, with its hash. Caches that git ignores don't count as a change."""
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob("*")
            if p.is_file() and not {"__pycache__", "node_modules", ".venv"} & set(p.relative_to(folder).parts)}


def shown(key, command, texts, fixed):
    """(did every stated output appear, was the project changed) for one run in a fresh copy."""
    with tempfile.TemporaryDirectory() as tmp:
        project = corpus.build(key, pathlib.Path(tmp) / "project", fixed)
        before = snapshot(project)
        try:
            output = corpus.run(["bash", "-c", command], project, tmp, TIMEOUT)[1]
        except subprocess.TimeoutExpired:
            output = ""
        output = " ".join(output.split())
        return all(" ".join(text.split()) in output for text in texts), snapshot(project) != before


def verdict(key, command, texts):
    if not command or not texts:
        return "no proof given"
    on_project, changed = shown(key, command, texts, fixed=False)
    if changed:
        return "changed the project"
    if not on_project:
        return "not shown"
    return "shows on both" if shown(key, command, texts, fixed=True)[0] else "checks out"


def check(key, report):
    with ThreadPoolExecutor(4) as pool:
        found = parse(report)
        results = pool.map(lambda f: verdict(key, f[1], f[2]), found)
        return [{"finding": f[0], "verdict": v} for f, v in zip(found, results)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    root = pathlib.Path(parser.parse_args().root)
    for run_id, info in json.loads((root / "map.json").read_text()).items():
        if info["arm"] == "v2" and (root / run_id / "reply.md").exists():
            for row in check(corpus.find(info["project"]), (root / run_id / "reply.md").read_text()):
                print(run_id, info["project"], row["verdict"], "|", row["finding"])


if __name__ == "__main__":
    main()

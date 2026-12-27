"""Checks on the shipped files. Run: python3 -I tests/check_skill.py

Version 1's SKILL.md breaks most of these rules on purpose of this rebuild, so while that exact file is
still in place only the install-path check runs on it. Any other SKILL.md gets every check.
"""
import hashlib
import json
import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
VERSION_1 = "c7f6ee880897bb87"
SPEC_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
MAX_LINES, MAX_BYTES, MAX_DESCRIPTION = 220, 18_000, 1024

# Facts that go stale or need a source. A line may keep one with: <!-- allow: reason, source URL -->
VOLATILE = {
    "model name": r"\b(opus|sonnet|haiku|fable|gpt-?\d|gemini)\b",
    "CVE id": r"\bCVE-\d{4}-\d+",
    "statistic": r"\d+(\.\d+)?\s?%|\b\d+(\.\d+)?x (faster|better|more)\b",
    "date": r"\bas of (\w+ )?20\d\d\b|\b20\d\d-\d\d-\d\d\b",
    "version": r"\b(next\.?js|react|node|python|typescript|solana)\s+v?\d+(\.\d+)*\b",
    "price": r"[$€]\d+(\.\d+)?\b",
    "count of own parts": r"\b\d+[- ](items?|smells?|patterns?|personas?|phases?|checks|auditors?)\b",
    "remembered framework API": r"\b(unstable_cache|cacheTag|cacheLife|updateTag|revalidateTag|getSignatureStatuses|"
                                r"skipPreflight|lastValidBlockHeight|createAssociatedTokenAccountIdempotent)\b|-pooler\b",
    "superlative": r"\b(highest-signal|gets smarter|no hallucinat\w+|any codebase|guarantee[sd]?)\b",
    "leftover note": r"\b(this session|if released|research-doc)\b",
}
ALLOW = re.compile(r"<!-- allow: .{10,}https?://\S+ -->")


def volatile(text):
    """(line number, kind, line) for every fact that needs a source."""
    return [(n, kind, line.strip()) for n, line in enumerate(text.splitlines(), 1) if not ALLOW.search(line)
            for kind, pattern in VOLATILE.items() if re.search(pattern, line, re.I)]


def frontmatter(text):
    found = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not found:
        return None
    return dict(re.findall(r"^([\w-]+):[ \t]*(.*)$", found.group(1), re.M))


def skill_problems(text):
    problems, meta = [], frontmatter(text)
    if meta is None:
        return ["SKILL.md has no frontmatter"]
    if set(meta) - SPEC_KEYS:
        problems.append(f"keys claude.ai uploads refuse: {sorted(set(meta) - SPEC_KEYS)}")
    if meta.get("name") != "slopcheck":
        problems.append("the name must stay slopcheck")
    if not 0 < len(meta.get("description", "")) <= MAX_DESCRIPTION:
        problems.append("description must be 1 to 1024 characters")
    if text.count("\n") > MAX_LINES:
        problems.append(f"{text.count(chr(10))} lines, limit {MAX_LINES}")
    if len(text.encode()) > MAX_BYTES:
        problems.append(f"{len(text.encode())} bytes, limit {MAX_BYTES}")
    if not text.isascii():
        problems.append("not plain ASCII, so the CLI could damage it while downloading")
    return problems + [f"SKILL.md:{n}: {kind}: {line[:80]}" for n, kind, line in volatile(text)]


def link_problems(name, text, root=ROOT):
    links = re.findall(r"\]\((?!https?:|#|mailto:)([^)#]+)", text)
    return [f"{name}: broken link {link}" for link in links if not (root / link).exists()]


def zip_problems(path, skill):
    if not path.exists():
        return ["slopcheck.zip is missing"]
    with zipfile.ZipFile(path) as archive:
        if archive.namelist() != ["slopcheck/SKILL.md"]:
            return [f"slopcheck.zip holds {archive.namelist()}"]
        return [] if archive.read("slopcheck/SKILL.md") == skill else ["slopcheck.zip and SKILL.md differ"]


def readme_problems(text, root=ROOT):
    """Numbers between the measured markers must appear in the results file."""
    block = re.search(r"<!-- measured -->(.*?)<!-- /measured -->", text, re.S)
    if not block:
        return ["README.md has no measured block"]
    results = root / "eval" / "results" / "summary.json"
    known = set(re.findall(r"\d+(?:\.\d+)?", json.dumps(json.loads(results.read_text())))) if results.exists() else set()
    return [f"README.md: {n} isn't in the results file" for n in re.findall(r"\d+(?:\.\d+)?", block.group(1)) if n not in known]


COST = "times the plain request's processed tokens"


def result_table_problems(name, text, root=ROOT):
    """Each result row must show version 2's number first and the plain request's second, as in the results file."""
    results = json.loads((root / "eval" / "results" / "summary.json").read_text())
    ours, plain = results["version 2"], results["plain request"]
    problems = []
    wanted = [(kind, label, [f"{arm['planted defects'][kind]['found']} of {arm['planted defects'][kind]['planted']}" for arm in (ours, plain)])
              for kind, label in (("weak test", r"weak tests|can't catch a break"), ("false claim", "false claims[^|]*found"), ("logic", "logic"))]
    wanted.append(("false alarms", "false alarms", [str(arm["false alarms"]) for arm in (ours, plain)]))
    cost = f"{results[COST]} times the tokens"
    if cost not in text:
        problems.append(f"{name}: doesn't say {cost}")
    for kind, label, want in wanted:
        rows = [[c.strip(" *") for c in line.strip("|").split("|")] for line in text.splitlines()
                if re.match(rf"\|[^|]*({label})[^|]*\|", line, re.I)]
        if not any(row[1:] == want for row in rows):
            problems.append(f"{name}: no row says {want[0]} against {want[1]} for {kind}")
    return problems


def frozen_problems(root=ROOT):
    """Once version 2 is frozen for the evaluation, no installed file may change."""
    path = root / "eval" / "frozen.json"
    frozen = json.loads(path.read_text()) if path.exists() else {}
    return [f"{name} changed after it was frozen for the evaluation" for name, digest in frozen.items()
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest]


def main():
    skill = (ROOT / "SKILL.md").read_bytes()    # every install downloads this path
    if hashlib.sha256(skill).hexdigest().startswith(VERSION_1):
        print("SKILL.md is still version 1: only the install path was checked")
        return 0
    text, readme = skill.decode(), (ROOT / "README.md").read_text()
    problems = skill_problems(text) + link_problems("SKILL.md", text) + link_problems("README.md", readme)
    problems += zip_problems(ROOT / "slopcheck.zip", skill) + frozen_problems()
    if (ROOT / "eval" / "results").exists():
        problems += readme_problems(readme) + result_table_problems("README.md", readme)
        for method in (ROOT / "eval" / "results").glob("*/METHOD.md"):
            problems += result_table_problems(method.parent.name, method.read_text())
    print("\n".join(problems) or "ok")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())

"""Write audit/MIGRATION-v1.csv: where every item, smell and persona of version 1 went.  python3 -I audit/design/migration.py

A destination is a phrase that must occur in the new SKILL.md, or "dropped". tests/test_migration.py checks both.
"""
import csv
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
V1 = "0204ba520d7954d8bef997a6d2933d3b0f35a184"

KEPT = {
    "bound": "wrong logic at a boundary",
    "twin": "a rule applied in one place and not in its twin",
    "number": "numbers that lose precision, or are rounded differently in two places",
    "swallow": "an error caught and dropped",
    "invented": "a call to something that doesn't exist",
    "stub": "a feature that is a stub",
    "sample": "test or sample data left in a real path",
    "async": "async work that nobody waits for",
    "docs": "docs, comments or help text that describe something else",
    "repeat": "repeated, already done",
    "after": "what is really on disk or in the data afterwards",
    "failure": "bad input, something that isn't there",
    "told": "Check what the user is told",
    "exit": "the exit status",
    "entry": "the command, the public function, the endpoint",
    "empty": "empty, one, many",
    "rank": "can the user take an action, see success, and get the wrong result?",
    "break": "Break the behaviour behind the claim",
    "wrongtest": "A test that expects the wrong answer keeps the bug in place",
    "off": "what is switched off (skipped tests, ignored type or build errors)",
    "together": "two at once, a job stopped halfway, dates in another time zone",
    "notice": "Would a test notice?",
    "claims": "Look in the README, docs, docstrings",
    "commits": "commit or PR text",
}
DROPPED = {
    "money": "rule for money or blockchain code only; tested when the project makes a claim about it",
    "stale": "remembered framework or platform rule; goes out of date and had no source",
    "style": "style or structure, not whether the project does what it says",
    "security": "security; belongs to a security review",
    "ops": "operations advice; there is no claim to test",
    "scanner": "a dependency scanner does this reliably",
    "narrow": "too narrow for a general list; tested when the project makes a claim about it",
    "wrong": "partly false: equal address strings do compare equal (audit M8)",
    "name": "a name with no step attached; it never did anything defined (audit H6)",
}
ITEMS = """
1 number 2 number 3 number 4 number 5 number 6 bound 7 bound 8 money 9 money 10 repeat 11 money 12 security 13 security 14 failure
15 after 16 bound 17 security 18 money 19 repeat 20 swallow 21 stale 22 stale 23 stale 24 stale 25 stale 26 stale 27 wrong
28 stale 29 failure 30 ops 31 number 32 stale 33 stale 34 stale 35 stale 36 stale 37 stale 38 failure 39 style 40 style
41 number 42 together 43 docs 44 entry 45 swallow 46 swallow 47 style 48 security 49 swallow 50 told 51 told 52 narrow
53 repeat 54 told 55 together 56 stale 57 together 58 narrow 59 repeat 60 repeat 61 narrow 62 narrow 63 rank 64 after
65 security 66 narrow 67 rank 68 repeat 69 empty 70 security 71 narrow 72 after 73 narrow 74 stale 75 told 76 twin
77 after 78 after 79 ops 80 ops 81 ops 82 ops 83 security 84 security 85 ops 86 ops 87 security 88 scanner 89 scanner
90 invented 91 invented 92 invented 93 stale 94 style 95 scanner 96 style 97 style 98 twin 99 twin 100 style 101 style
102 style 103 stub 104 style 105 style 106 swallow 107 style 108 style 109 twin 110 stale 111 stale 112 stale 113 stale
114 stale 115 security 116 security 117 security 118 style 119 stale 120 stale 121 stale 122 off 123 stale 124 stale
125 stale 126 together 127 narrow 128 security 129 ops 130 ops 131 ops 132 after 133 ops 134 ops 135 async 136 security
137 repeat 138 failure 139 security 140 stale 141 stale 142 narrow 143 ops 144 narrow 145 security 146 security 147 security
148 security 149 security 150 security 151 wrongtest 152 notice 153 narrow 154 claims 155 claims 156 docs 157 claims 158 commits
"""
SMELLS = """
1 invented 2 break 3 wrongtest 4 swallow 5 style 6 style 7 twin 8 style 9 style 10 style 11 sample 12 style 13 number 14 wrong
15 swallow 16 async 17 narrow 18 style 19 docs 20 number 21 number 22 twin 23 stub 24 stale 25 twin
"""
PERSONAS = ("name claims invented after name wrongtest swallow rank scanner "
            "number entry together narrow stale narrow ops money exit narrow").split()


def pairs(text):
    words = text.split()
    return dict(zip(map(int, words[::2]), words[1::2]))


def legacy():
    """(id, line number, text) for every checklist item, smell and persona in version 1."""
    text = subprocess.run(["git", "show", f"{V1}:SKILL.md"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    part, people, found = "", 0, []
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            part = line
        item = re.match(r"(\d+)\. (.*)", line)
        if item and "Appendix A" in part:
            found.append((f"item-{item[1]}", number, item[2]))
        elif item and "Appendix B" in part:
            found.append((f"smell-{item[1]}", number, item[2]))
        elif line.startswith("| **The ") and "Auditor Library" in part:
            people += 1
            found.append((f"persona-{people}", number, line.split("|")[1].strip()))
    return found


def rows():
    calls = {f"item-{n}": c for n, c in pairs(ITEMS).items()}
    calls.update({f"smell-{n}": c for n, c in pairs(SMELLS).items()})
    calls.update({f"persona-{n}": c for n, c in enumerate(PERSONAS, 1)})
    for legacy_id, line, text in legacy():
        call = calls[legacy_id]
        yield {"legacy_id": legacy_id, "legacy_file:line": f"SKILL.md:{line}", "text": text.replace("*", "")[:110],
               "dest": KEPT.get(call, "dropped"), "reason": DROPPED.get(call, "covered by this line")}


if __name__ == "__main__":
    with (ROOT / "audit" / "MIGRATION-v1.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, ["legacy_id", "legacy_file:line", "text", "dest", "reason"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows())

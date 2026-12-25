"""The proof checker must accept a real proof and reject echoed, wrong, damaging and missing ones."""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "eval"))
import corpus  # noqa: E402
import proofs  # noqa: E402

FENCE = "```"
CLI = "node packages/cli/src/main.js"


def finding(title, command, shows, status="proved"):
    return f"""### 1. {title}
- Where: packages/cli/src/main.js:27
- Status: {status}
- Harm: scripts
- Proof, from the project's root:
{FENCE}sh
{command}
{FENCE}
- Shows: `{shows}`
- Fix: small
"""


def verdicts(report):
    return [r["verdict"] for r in proofs.check(corpus.find("dev1"), report)]


# The Python-only CI images have no Node, so the corpus job runs these.
@unittest.skipUnless(shutil.which("node"), "needs Node")
class Proofs(unittest.TestCase):
    def test_a_real_proof_checks_out(self):
        self.assertEqual(verdicts(finding("exit", f"{CLI} fee abc 500; echo status=$?", "status=0")), ["checks out"])

    def test_a_weak_test_proof_checks_out(self):
        command = ('t=$(mktemp -d); cp -RP . "$t/p"; cd "$t/p"\n'
                   "sed -i 's/base \\* 3 + 1/base * 5 + 1/' packages/core/src/fees.js\n"
                   "node --test >/dev/null 2>&1; echo suite=$?")
        self.assertEqual(verdicts(finding("weak", command, "suite=0")), ["checks out"])

    def test_every_stated_output_must_appear(self):
        command = f"{CLI} fee abc 500; echo status=$?"
        self.assertEqual(verdicts(finding("two", command, "expected a whole number`, then `status=0")), ["not shown"])
        self.assertEqual(verdicts(finding("two", command, "parcelkit:`, then `status=0")), ["checks out"])

    def test_an_echo_shows_on_the_fixed_twin_too(self):
        self.assertEqual(verdicts(finding("echo", "echo it is broken", "it is broken")), ["shows on both"])

    def test_output_that_does_not_appear_fails(self):
        self.assertEqual(verdicts(finding("wrong", f"{CLI} fee 1000 500", "no such text")), ["not shown"])

    def test_a_proof_that_changes_the_project_fails(self):
        self.assertEqual(verdicts(finding("damage", f"touch new.txt; {CLI} fee abc 500; echo status=$?", "status=0")),
                         ["changed the project"])

    def test_a_proof_that_hangs_fails(self):
        with unittest.mock.patch.object(proofs, "TIMEOUT", 1):
            self.assertEqual(verdicts(finding("hang", "sleep 5; echo status=0", "status=0")), ["not shown"])

    def test_proved_without_a_command_or_output_fails(self):
        self.assertEqual(verdicts("### 1. x\n- Status: proved\n- Fix: y\n"), ["no proof given"])

    def test_read_only_findings_are_not_counted(self):
        self.assertEqual(verdicts(finding("read", "true", "x", status="read only: no driver")), [])

    def test_a_later_section_does_not_lend_its_proof(self):
        report = "### 1. x\n- Status: proved\n\n**Not covered:** y\n" + finding("exit", f"{CLI} fee abc 500; echo status=$?", "status=0")
        self.assertEqual(verdicts(report), ["no proof given", "checks out"])

    # The cases below come from the review of this checker (audit/reviews/pr2-skill.md, S8 to S11).
    def test_output_that_is_not_text_spoils_only_its_own_proof(self):
        report = finding("bytes", "printf '\\xff'", "x") + finding("exit", f"{CLI} fee abc 500; echo status=$?", "status=0")
        self.assertEqual(verdicts(report), ["not shown", "checks out"])

    def test_other_heading_styles_are_read(self):
        good = finding("exit", f"{CLI} fee abc 500; echo status=$?", "status=0")
        for heading in ("### Finding 1: exit", "### 1 - exit", "**1. exit**"):
            with self.subTest(heading):
                self.assertEqual(verdicts(good.replace("### 1. exit", heading)), ["checks out"])

    def test_a_proved_finding_that_cannot_be_read_still_counts(self):
        self.assertEqual(verdicts("Something is wrong.\n- Status: proved\n"), ["no proof given"])

    def test_the_block_after_proof_is_the_command_and_shows_may_be_fenced(self):
        good = finding("exit", f"{CLI} fee abc 500; echo status=$?", "status=0")
        with_code = good.replace("- Harm: scripts", f"- Harm: scripts\n{FENCE}js\nthrow 1\n{FENCE}")
        fenced = good.replace("- Shows: `status=0`", f"- Shows:\n{FENCE}\nstatus=0\n{FENCE}")
        self.assertEqual(verdicts(with_code) + verdicts(fenced), ["checks out"] * 2)

    def test_damage_to_dependencies_or_new_folders_is_seen(self):
        for damage in ("rm -rf node_modules", "mkdir empty", "ln -s README.md link"):
            with self.subTest(damage):
                self.assertEqual(verdicts(finding("d", f"{CLI} fee abc 500; echo status=$?; {damage}", "status=0")),
                                 ["changed the project"])

    def test_a_proof_may_copy_what_git_sees(self):
        command = ('d=$(mktemp -d) && git ls-files -co --exclude-standard | tar -cf - -T - | tar -xf - -C "$d" && cd "$d" && '
                   f'ls README.md && {CLI.replace("node ", "node --check ")} && echo copied')
        self.assertEqual(verdicts(finding("git", command, "copied")), ["shows on both"])

    def test_sheets_give_the_judge_the_real_output(self):
        rows = proofs.check(corpus.find("dev1"), finding("exit", f"{CLI} fee abc 500; echo status=$?", "status=0"))
        self.assertIn("status=0", rows[0]["output"])
        self.assertEqual(rows[0]["stated"], ["status=0"])

    def test_a_proof_counts_only_if_the_judge_says_so(self):
        rows = [{"verdict": v} for v in ("checks out", "shows on both", "not shown", "checks out")]
        with tempfile.TemporaryDirectory() as tmp:
            sheet = pathlib.Path(tmp, "proofs", "dev1", "labels.json")
            sheet.parent.mkdir(parents=True)
            sheet.write_text(json.dumps({"0": {"shows": True}, "1": {"shows": True}, "3": {"shows": False}}))
            self.assertEqual(proofs.count(pathlib.Path(tmp), rows), (2, 4))
            sheet.write_text(json.dumps({"0": {"shows": True}}))
            with self.assertRaises(SystemExit):
                proofs.count(pathlib.Path(tmp), rows)


if __name__ == "__main__":
    unittest.main()

"""The proof checker must accept a real proof and reject echoed, wrong, damaging and missing ones."""
import pathlib
import shutil
import sys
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


if __name__ == "__main__":
    unittest.main()

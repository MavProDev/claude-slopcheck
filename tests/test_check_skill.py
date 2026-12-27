import hashlib
import importlib.util
import json
import pathlib
import subprocess
import tempfile
import unittest
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_skill", HERE / "check_skill.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

GOOD = "---\nname: slopcheck\ndescription: Checks what a project claims.\n---\n\nRun the tests in a copy.\n"
V1 = "0204ba520d7954d8bef997a6d2933d3b0f35a184"
# Lines of version 1 that must never come back.
LEGACY_BAD = [3, 93, 114, 271, 272, 383, 385, 399, 449, 474, 506]
KNOWN_MISS = [449]    # "Ordered by signal strength": an unsourced claim that only a reader can catch


class SkillTest(unittest.TestCase):
    def test_a_good_file_passes(self):
        self.assertEqual(check.skill_problems(GOOD), [])

    def test_each_rule_can_fail(self):
        for bad in ("no frontmatter", GOOD.replace("name: slopcheck", "name: other"), GOOD + "\n" * 230, GOOD + "x" * 18_000,
                    GOOD + "caf\u00e9", GOOD.replace("\n---\n\n", "\nargument-hint: x\n---\n\n"),
                    GOOD.replace("Checks what a project claims.", "x" * 1025), GOOD + "finds 40% more bugs"):
            self.assertTrue(check.skill_problems(bad), bad[:60])

    def test_an_allowed_fact_needs_a_source(self):
        self.assertEqual(check.volatile("90% <!-- allow: from the paper, https://example.com/x -->"), [])
        self.assertTrue(check.volatile("90% <!-- allow: trust me, really -->"))

    def test_lint_catches_version_1_lines(self):
        shown = subprocess.run(["git", "show", f"{V1}:SKILL.md"], cwd=HERE.parent, capture_output=True, text=True)
        if shown.returncode:
            self.skipTest("version 1 isn't in this shallow clone")
        lines = shown.stdout.splitlines()
        missed = [n for n in LEGACY_BAD if not check.volatile(lines[n - 1])]
        self.assertEqual(missed, KNOWN_MISS)

    def test_links_and_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self.assertTrue(check.link_problems("README.md", "[x](../fortress/)", root))
            with zipfile.ZipFile(root / "a.zip", "w") as archive:
                archive.writestr("slopcheck/SKILL.md", GOOD)
            self.assertEqual(check.zip_problems(root / "a.zip", GOOD.encode()), [])
            self.assertTrue(check.zip_problems(root / "a.zip", b"other"))
            self.assertTrue(check.readme_problems("<!-- measured -->found 31<!-- /measured -->", root))

    def test_a_frozen_file_may_not_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "eval").mkdir()
            (root / "SKILL.md").write_text("one")
            self.assertEqual(check.frozen_problems(root), [])
            digest = hashlib.sha256(b"one").hexdigest()
            (root / "eval" / "frozen.json").write_text(json.dumps({"SKILL.md": digest}))
            self.assertEqual(check.frozen_problems(root), [])
            (root / "SKILL.md").write_text("two")
            self.assertTrue(check.frozen_problems(root))


class ResultTableTest(unittest.TestCase):
    def test_the_real_pages_pass_and_swapped_or_wrong_numbers_fail(self):
        text = (check.ROOT / "README.md").read_text()
        self.assertEqual(check.result_table_problems("README.md", text), [])
        for old, new in (("| **16 of 18** | 6 of 18 |", "| 6 of 18 | **16 of 18** |"), ("| **16 of 18** |", "| **18 of 18** |"),
                         ("| 16 of 18 | 18 of 18 |", "| 18 of 18 | 16 of 18 |"), ("| False alarms | 0 | 0 |", "| False alarms | 0 | 5 |"),
                         ("2.2 times the tokens", "5 times the tokens")):
            self.assertIn(old, text)
            self.assertTrue(check.result_table_problems("README.md", text.replace(old, new)), new)


if __name__ == "__main__":
    unittest.main()

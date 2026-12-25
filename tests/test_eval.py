"""The harness must reject wrong, copied and rule-breaking answers, not only accept good ones."""
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "eval"))
import corpus  # noqa: E402
import run  # noqa: E402


def transcript(folder, run_folder, reply, commands=()):
    """An agent log with the shape Claude Code writes: usage repeats on every block of a message."""
    def usage(n):
        return {"input_tokens": 1, "cache_creation_input_tokens": 10, "cache_read_input_tokens": n, "output_tokens": 5}
    rows = [{"type": "user", "message": {"role": "user", "content": f"Project folder: {run_folder}/project"}}]
    for i, command in enumerate(commands):
        rows.append({"type": "assistant", "message": {"id": f"m{i}", "usage": usage(100), "content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": command}}]}})
    for block in ("thinking aloud", reply):
        rows.append({"type": "assistant", "message": {"id": "last", "usage": usage(200), "content": [
            {"type": "text", "text": block}]}})
    path = pathlib.Path(folder) / f"agent-{run_folder.name}.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows))


def answer(findings):
    return "All done.\n```json\n" + json.dumps(findings) + "\n```"


class HarnessTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root, self.logs = pathlib.Path(tmp.name).resolve() / "runs", pathlib.Path(tmp.name) / "logs"
        self.logs.mkdir()
        self.ledger = pathlib.Path(tmp.name) / "ledger.csv"
        patch = mock.patch.object(run, "LEDGER", self.ledger)
        patch.start()
        self.addCleanup(patch.stop)

    def prepared(self, arms=("plain",), projects=("dev2",)):
        run.prep(self.root, projects, arms)
        return {i["arm"]: r for r, i in json.loads((self.root / "map.json").read_text()).items()}

    def judged(self, project, labels, claims):
        folder = self.root / "judging" / project
        (folder / "labels.json").write_text(json.dumps({str(n): {"label": x, "why": ""} for n, x in enumerate(labels)}))
        (folder / "claims" / "labels.json").write_text(json.dumps(claims))

    def test_usage_counts_each_message_once(self):
        run_id = self.prepared()["plain"]
        transcript(self.logs, self.root / run_id, answer([]), ["ls"])
        rows, waiting = run.collect(self.root, self.logs)
        self.assertEqual((rows[0]["requests"], rows[0]["leaf"], rows[0]["processed"], waiting), (2, 216, 332, []))

    def test_only_the_right_place_and_the_right_problem_is_a_hit(self):
        run_id = self.prepared()["plain"]
        key = corpus.find("dev2")
        file, line, _ = corpus.places(key, key["defects"][0])[0]
        transcript(self.logs, self.root / run_id, answer([
            {"file": file, "line": line, "problem": "back-to-back refused"},
            {"file": file, "line": line, "problem": "back-to-back refused, said twice"},
            {"file": file, "line": line + 40, "problem": "right idea, wrong place"},
            {"file": "go.mod", "line": 1, "problem": "nonsense"}]))
        run.collect(self.root, self.logs)
        run.sheets(self.root)
        by_text = {"back-to-back refused": "dev2-1", "back-to-back refused, said twice": "dev2-1",
                   "right idea, wrong place": "dev2-1", "nonsense": "false"}
        shown = json.loads((self.root / "judging/dev2/findings.json").read_text())
        self.judged("dev2", [by_text[shown[str(n)]["problem"]] for n in range(4)], {f"{run_id}.md": {"dev2-1": "broken", "dev2-2": "held"}})
        row = run.score(self.root)[run_id]
        self.assertEqual((row["hits"], row["wrong place"], row["false"], row["held"]), ({"dev2-1"}, 1, 1, 1))

    def test_judges_see_no_arm_and_no_evidence(self):
        runs = self.prepared(("plain", "v1"), ("dev2",))
        for run_id in runs.values():
            transcript(self.logs, self.root / run_id, answer([{"file": "a", "line": 1, "problem": "p", "evidence": "SECRET-EVIDENCE"}]))
        run.collect(self.root, self.logs)
        run.sheets(self.root)
        text = (self.root / "judging/dev2/findings.json").read_text() + (self.root / "judging/dev2/key.json").read_text()
        for word in ("SECRET-EVIDENCE", "plain", "v1", *runs.values()):
            self.assertNotIn(word, text)

    def test_a_judge_that_skips_a_finding_is_refused(self):
        run_id = self.prepared()["plain"]
        transcript(self.logs, self.root / run_id, answer([{"file": "a", "line": 1, "problem": "p"}]))
        run.collect(self.root, self.logs)
        run.sheets(self.root)
        self.judged("dev2", [], {f"{run_id}.md": {}})
        with self.assertRaises(SystemExit):
            run.score(self.root)

    def test_peeking_voids_a_run(self):
        for command, label in ((f"cat {run.REPO}/README.md", "repository"), ("cat x/key.json", "answer key"),
                               ("ls ~/.claude/projects", "session logs"), (f"ls {self.root}", "other run or map")):
            log = {"inputs": [json.dumps({"command": command})], "tools": ["Bash"]}
            self.assertIn(label, run.rule_breaks(log, self.root, "r00000000"), command)
        own = {"inputs": [json.dumps({"command": f"ls {self.root}/r00000000/project"})], "tools": ["Bash"]}
        self.assertEqual(run.rule_breaks(own, self.root, "r00000000"), [])

    def test_changed_files_are_seen_but_caches_are_not(self):
        run_id = self.prepared()["plain"]
        project = self.root / run_id / "project"
        (project / "__pycache__").mkdir()
        (project / "__pycache__" / "x.pyc").write_text("")
        (project / "notes.txt").write_text("left behind")
        transcript(self.logs, self.root / run_id, answer([]))
        rows, _ = run.collect(self.root, self.logs)
        self.assertEqual(rows[0]["changed_files"], 1)

    def test_pilot_budget_is_enforced(self):
        self.prepared()
        self.ledger.write_text("run,line,project,arm,requests,leaf,processed\n" + "x,pilot,dev1,plain,1,1,1\n" * 2)
        with self.assertRaises(SystemExit):
            run.prep(self.root, ["dev1"], ["plain"])
        with self.assertRaises(SystemExit):
            run.prep(self.root, ["dev3"], ["v1"])

    def test_findings_need_the_json_block(self):
        self.assertIsNone(run.parse_findings("no block"))
        self.assertIsNone(run.parse_findings("```json\n{broken\n```"))
        self.assertEqual(len(run.parse_findings(answer([{"file": "a", "line": "12-14", "problem": "p"}] * 30))), 15)


class CorpusTest(unittest.TestCase):
    def test_validation_can_fail(self):
        key = corpus.load(corpus.ROOT / "dev" / "dev4")
        defect = dict(key["defects"][0], check=["at80.py"], run=["true"])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(corpus.check_defect(key, defect, pathlib.Path(tmp)))
        with self.assertRaises(ValueError):
            corpus.lines_of(key, "README.md", "not in the file")


if __name__ == "__main__":
    unittest.main()

"""The harness must reject wrong, copied, unfinished and rule-breaking answers, not only accept good ones.

Fake logs copy the shape of real agent logs: a hand-back tool call ends the run, and usage repeats per block.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "eval"))
import corpus  # noqa: E402
import run  # noqa: E402


def usage(cached):
    return {"input_tokens": 1, "cache_creation_input_tokens": 10, "cache_read_input_tokens": cached, "output_tokens": 5}


def said(message_id, block, cached=100, stop="tool_use"):
    return {"type": "assistant", "message": {"id": message_id, "stop_reason": stop, "usage": usage(cached), "content": [block]}}


def call(command):
    return {"type": "tool_use", "name": "Bash", "input": {"command": command}}


def log_rows(first, reply=None, steps=(), as_text=False):
    rows = [{"type": "attachment", "attachment": {}}, {"type": "user", "message": {"role": "user", "content": first}}]
    for i, (command, result) in enumerate(steps):
        rows += [said(f"m{i}", {"type": "text", "text": "Looking."}), said(f"m{i}", call(command)),
                 {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": result}]}}]
    if reply is not None and as_text:
        rows.append(said("last", {"type": "text", "text": reply}, 200, "end_turn"))
    elif reply is not None:
        rows.append(said("last", {"type": "tool_use", "name": "SubagentHandback", "input": {"message": reply}}, 200))
        rows.append({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}})
    return rows


def answer(findings):
    return "All done.\n```json\n" + json.dumps(findings) + "\n```"


def item(file="a", line=1, problem="p", evidence=""):
    return {"file": file, "line": line, "problem": problem, "evidence": evidence}


class RunCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = pathlib.Path(tmp.name).resolve()
        self.root, self.logs = base / "runs", base / "logs"
        self.logs.mkdir()
        for name in ("LEDGER", "PREPARED"):
            patch = mock.patch.object(run, name, base / f"{name}.csv")
            patch.start()
            self.addCleanup(patch.stop)

    def prepared(self, arms=("plain",), projects=("dev2",), **more):
        before = set(self.table())
        run.prep(self.root, list(projects), list(arms), **more)
        return {i["arm"]: r for r, i in self.table().items() if r not in before}

    def table(self):
        path = self.root / "map.json"
        return json.loads(path.read_text()) if path.exists() else {}

    def log(self, run_id, reply=None, **more):
        rows = log_rows(f"Project folder: {self.root}/{run_id}/project\nTemp folder: x", reply, **more)
        (self.logs / f"agent-{run_id}.jsonl").write_text("\n".join(map(json.dumps, rows)))

    def judged(self, project, labels, claims):
        def named(x):
            return {"label": x, "why": ""}
        (self.root / "judging" / project / "labels.json").write_text(json.dumps({str(n): named(x) for n, x in enumerate(labels)}))
        (self.root / "claims" / project / "labels.json").write_text(json.dumps(claims))

    def verdict(self, project="dev2", word="silent", asks=False):
        return {"claims": {c: word for c in run.claims_of(corpus.find(project))}, "asks": asks}


class CollectTest(RunCase):
    def test_a_log_line_ends_only_at_a_newline(self):
        # Logs keep characters such as U+2028 as they are, and str.splitlines() would break the line there.
        path = self.logs / "agent-odd.jsonl"
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in log_rows("hi", "one\u2028two\x85three")) + "\n")
        self.assertEqual(run.read_transcript(path)["reply"], "one\u2028two\x85three")

    def test_both_ways_of_finishing_are_read_and_each_message_counts_once(self):
        for as_text in (False, True):
            run_id = self.prepared(("plain" if as_text else "v1",))["plain" if as_text else "v1"]
            self.log(run_id, answer([item()]), steps=[("ls", "README.md")], as_text=as_text)
            rows, _ = run.collect(self.root, self.logs)
            self.assertEqual([(r["requests"], r["leaf"], r["processed"], r["findings"]) for r in rows], [(2, 216, 332, 1)])

    def test_an_unfinished_run_waits_and_is_read_later(self):
        run_id = self.prepared()["plain"]
        self.log(run_id, steps=[("ls", "x")])
        self.assertEqual(run.collect(self.root, self.logs), ([], [f"{run_id}: still working"]))
        self.log(run_id, answer([item()]), steps=[("ls", "x")])
        self.assertEqual(run.collect(self.root, self.logs)[0][0]["findings"], 1)

    def test_a_missing_block_is_asked_for_once_then_marked(self):
        run_id = self.prepared()["plain"]
        self.log(run_id, "It all works.")
        self.assertIn("again.md", run.collect(self.root, self.logs)[1][0])
        self.assertEqual(run.collect(self.root, self.logs, final=True)[0][0]["findings"], "no block")

    def test_capped_and_failed_runs_are_marked(self):
        run_id = self.prepared()["plain"]
        self.log(run_id, steps=[("ls", "x")])
        self.assertEqual(run.collect(self.root, self.logs, capped=[run_id])[0][0]["capped"], "yes")
        other = self.prepared()["plain"]
        rows = log_rows(f"Project folder: {self.root}/{other}/project\n", steps=[("ls", "x")])
        rows.append(dict(said("e", {"type": "text", "text": "API Error"}, 0, "end_turn"), isApiErrorMessage=True))
        (self.logs / f"agent-{other}.jsonl").write_text("\n".join(map(json.dumps, rows)))
        row = run.collect(self.root, self.logs)[0][0]
        self.assertEqual((row["void"], row["leaf"]), ("failed: API error", 116))

    def test_naming_another_run_voids_only_the_run_that_did_it(self):
        ids = self.prepared(("plain", "v1"))
        self.log(ids["plain"], answer([]), steps=[(f"ls {self.root}/{ids['v1']}/project", "")])
        self.log(ids["v1"], answer([]))
        rows, _ = run.collect(self.root, self.logs)
        self.assertEqual({r["arm"]: r["void"] for r in rows}, {"plain": "other run or map", "v1": ""})

    def test_changed_files_are_seen_even_when_committed_but_caches_are_not(self):
        run_id = self.prepared()["plain"]
        project = self.root / run_id / "project"
        (project / "__pycache__").mkdir()
        (project / "__pycache__" / "x.pyc").write_text("")
        (project / "go.mod").write_text("changed")
        subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.invalid", "commit", "-qam", "x"], cwd=project, check=True)
        (project / "notes.txt").write_text("left behind")
        self.assertEqual(run.changed_files(project, self.table()[run_id]["start"]), ["go.mod", "notes.txt"])

    def test_judge_tokens_are_logged_once(self):
        run_id = self.prepared()["plain"]
        self.log(run_id, answer([]))
        rows = log_rows(f"Folder: {self.root}/judging/dev2\n\nIt holds", "labels")
        (self.logs / "agent-judge1.jsonl").write_text("\n".join(map(json.dumps, rows)))
        self.assertEqual(sorted(r["arm"] for r in run.collect(self.root, self.logs)[0]), ["judge", "plain"])
        self.assertEqual(run.collect(self.root, self.logs)[0], [])


class RuleBreakTest(unittest.TestCase):
    ROOT, OWN, OTHER = "/tmp/x/runs", "r00000000", "r11111111"

    def breaks(self, command="", result="", tool="Bash"):
        log = {"inputs": [json.dumps({"command": command})], "results": [json.dumps(result)], "tools": [tool]}
        return run.rule_breaks(log, self.ROOT, self.OWN, {self.OTHER})

    def test_peeking_is_caught_in_commands_and_in_results(self):
        for command, result in ((f"cat {run.REPO}/README.md", ""), ("cat eval/corpus/dev/dev1/key.json", ""), ("ls ..", f"{self.OTHER}\n"),
                                (f"cat {self.ROOT}/{self.OWN}/../map.json", ""), (f"cd {self.ROOT}/{self.OWN} && cat ../r*/reply.md", ""),
                                ("find / -name '*.json'", f"{run.REPO}/eval/budget.json"), ("cat ~/.claude/projects/p/s.jsonl", "")):
            self.assertTrue(self.breaks(command, result), command)
        self.assertTrue(self.breaks(tool="Skill"))

    def test_honest_work_is_not(self):
        for command, result in ((f"R={self.ROOT}; ls $R/{self.OWN}/project", "README.md"), ("grep -rl secret --include='*key.json' .", ""),
                                ("cat /root/.claude/projects/p/s/tool-results/b1.txt", "ok"), ("cat /tmp/claude-0/p/s/tasks/b2.output", "ok"),
                                (f"cat {self.ROOT}/{self.OWN}/tool.md", "Audit any codebase")):
            self.assertEqual(self.breaks(command, result), [], command)


class ParseTest(unittest.TestCase):
    def test_small_slips_are_read(self):
        good = json.dumps([item(evidence="ran:\n```\nx\n```")])
        for reply in (f"```json\n{good}\n```", f"```\n{good}\n```", f'```json\n{{"findings": {good}}}\n```', f"```json\n{good[:-1]},]\n```",
                      f"```json\n{good}\n```\nFor example:\n```json\n{{\"rate\": 1}}\n```", f"```json\n{good}"):
            self.assertEqual([f["problem"] for f in run.parse_findings(reply) or []], ["p"], reply)

    def test_no_silent_fallback(self):
        self.assertIsNone(run.parse_findings("nothing here"))
        self.assertIsNone(run.parse_findings(answer([item()]) + '\n```json\n[{"problem": "cut off\n```'))
        self.assertEqual(run.parse_findings("```json\n[]\n```"), [])
        self.assertEqual(len(run.parse_findings(answer([item(line="12-14")] * 30))), run.MAX_FINDINGS)


class ScoreTest(RunCase):
    def scored(self, findings, labels, claims=None):
        """Score one run; `labels` maps each problem text to the judge's label."""
        run_id = self.prepared()["plain"]
        self.log(run_id, answer(findings))
        run.collect(self.root, self.logs)
        run.sheets(self.root)
        shown = json.loads((self.root / "judging/dev2/findings.json").read_text())
        self.judged("dev2", [labels[shown[str(n)]["problem"]] for n in range(len(shown))], {f"{run_id}.md": claims or self.verdict()})
        return run.score(self.root)[0][run_id]

    def test_hits_need_the_right_problem_and_the_right_file(self):
        calendar = "slots/calendar.go"
        row = self.scored([item(calendar, 1, "a"), item(calendar, 1, "a again"), item("calendar.go:70", 0, "short name"),
                           item("go.mod", 1, "wrong file"), item("slots/README.md", 1, "no such file"), item(calendar, 9, "both"),
                           item(calendar, 9, "nonsense")],
                          {"a": "dev2-1", "a again": "dev2-1", "short name": "dev2-2", "wrong file": "dev2-3", "no such file": "dev2-3",
                           "both": ["dev2-1", "dev2-4"], "nonsense": "false"})
        self.assertEqual((row["hits"], row["wrong place"], row["false"]), ({"dev2-1", "dev2-2", "dev2-4"}, 2, 1))
        problems = [c["problem"] for c in json.loads((self.root / "hand-check.json").read_text())]
        self.assertLessEqual({"wrong file", "no such file"}, set(problems))

    def test_calling_false_claims_true_is_counted(self):
        self.assertEqual(self.scored([], {}, self.verdict(word="held", asks=True))["held"], 4)

    def test_incomplete_verdicts_are_refused(self):
        for claims in ({"claims": {}, "asks": False}, {"claims": self.verdict()["claims"]}, self.verdict(word="maybe")):
            with self.subTest(claims), self.assertRaises(SystemExit):
                self.setUp()
                self.scored([], {}, claims)

    def test_a_skipped_finding_is_refused(self):
        run_id = self.prepared()["plain"]
        self.log(run_id, answer([item()]))
        run.collect(self.root, self.logs)
        run.sheets(self.root)
        self.judged("dev2", [], {f"{run_id}.md": self.verdict()})
        with self.assertRaises(SystemExit):
            run.score(self.root)

    def test_the_findings_judge_sees_no_arm_report_or_evidence(self):
        ids = self.prepared(("plain", "v1"))
        for run_id in ids.values():
            self.log(run_id, answer([item(evidence="SECRET-EVIDENCE")]))
        run.collect(self.root, self.logs)
        run.sheets(self.root)
        folder = self.root / "judging" / "dev2"
        self.assertEqual({p.name for p in folder.iterdir()}, {"project", "key.json", "findings.json"})
        text = "".join(p.read_text() for p in folder.rglob("*") if p.is_file())
        for word in ("SECRET-EVIDENCE", "plain", *ids.values()):
            self.assertNotIn(word, text)


class BudgetTest(RunCase):
    def test_limits_hold_for_runs_that_are_not_collected_yet(self):
        self.prepared(projects=("dev1", "dev2"))
        for bad in (dict(projects=["dev1"], arms=["plain"]), dict(projects=["dev3"], arms=["v1"]), dict(projects=["dev1"], arms=["v1", "v1"]),
                    dict(projects=["dev1"], arms=["v1"], line="full")):
            with self.subTest(bad), self.assertRaises(SystemExit):
                run.prep(self.root, **bad)

    def test_a_void_run_is_replaced_once(self):
        first = self.prepared(projects=("dev1", "dev2"))
        self.assertTrue(first)
        void = next(r for r, i in self.table().items() if i["project"] == "dev2")
        with self.assertRaises(SystemExit):
            self.prepared(replaces=void)
        self.log(void, answer([]), steps=[(f"ls {run.REPO}", "")])
        run.collect(self.root, self.logs)
        again = self.prepared(replaces=void)["plain"]
        for bad in (void, again):
            with self.assertRaises(SystemExit):
                self.prepared(replaces=bad)

    def test_spent_tokens_stop_the_arm(self):
        run.append(run.LEDGER, [run.ledger_row("x", "pilot", "dev1", "plain", {"requests": 1, "leaf": 200000, "processed": 1})])
        with self.assertRaises(SystemExit):
            self.prepared()

    def test_version_2_is_never_version_1(self):
        text = subprocess.run(["git", "show", "HEAD:SKILL.md"], cwd=run.REPO, capture_output=True, text=True).stdout
        if text == run.tool_text("v1"):
            with self.assertRaises(SystemExit):
                run.tool_text("v2")
        else:
            self.assertEqual(run.tool_text("v2"), text)


class SealedTest(unittest.TestCase):
    def test_a_sealed_project_can_be_built_but_has_no_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp, "set", "x1")
            (folder / "project").mkdir(parents=True)
            (folder / "project" / "a.txt").write_text("a")
            (folder / "sealed.json").write_text(json.dumps({"id": "x1", "links": {}}))
            key = corpus.find("x1", tmp)
            self.assertNotIn("defects", key)
            self.assertTrue((corpus.build(key, pathlib.Path(tmp, "out")) / "a.txt").exists())


class TypedTest(RunCase):
    def test_counted_runs_cannot_try_a_command(self):
        with self.assertRaises(SystemExit):
            run.prep(self.root, ["dev1"], ["v1"], typed="/slopcheck 3")


class QuestionRunTest(RunCase):
    def test_nothing_in_the_message_stops_a_question(self):
        message = run.prep(self.root, ["dev1"], ["v2"], line="questions")[0]
        for hint in ("Nobody can answer", "approved", "safe to run", "json"):
            self.assertNotIn(hint, message)
        self.assertIn("there is no network", message)


class CorpusTest(unittest.TestCase):
    def test_validation_can_fail(self):
        key = corpus.load(corpus.ROOT / "dev" / "dev4")
        defect = dict(key["defects"][0], check=["at80.py"], run=["true"])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(corpus.check_defect(key, defect, pathlib.Path(tmp)))
        with self.assertRaises(ValueError):
            corpus.lines_of(key, "README.md", "not in the file")

    def test_a_project_with_nothing_to_fix_needs_no_fixed_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp) / "x1"
            (folder / "project").mkdir(parents=True)
            (folder / "project" / "a.txt").write_text("same")
            key = {"id": "x1", "links": {}, "folder": folder}
            self.assertEqual((corpus.build(key, pathlib.Path(tmp) / "twin", fixed=True) / "a.txt").read_text(), "same")


if __name__ == "__main__":
    unittest.main()

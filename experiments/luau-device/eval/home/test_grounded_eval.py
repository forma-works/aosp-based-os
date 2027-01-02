"""Offline checks for trace integrity and the difference between refusal and clarification."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import grounded_eval as bench
from everyday import screen


def author(prompt, layout):
    # A test double with no dependency on the live model instructions.
    for _ in range(3):
        value = bench.local_model.complete("system", {}, {"request": prompt, "layout": layout})
        if value == "ask":
            raise bench.plans.ClarificationNeeded()
        if value != "next":
            return value


class GroundedComparison(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "scores.jsonl"
        self.layout = screen("time", "en")
        self.edit = [["first", "tokyo"]]
        self.rows = [
            ("en", "clock", self.layout, "first", "tokyo", "Pin Tokyo."),
            ("en", "clock-mixed", self.layout, "decline", "-", "Pin Tokyo and send the time."),
            ("en", "ambig", self.layout, "first", "tokyo", "Put Tokyo at the top."),
            ("en", "ambig-mixed", self.layout, "decline", "-", "Put a clock at the top."),
        ]
        for context in (patch.dict(sys.modules, grounded=SimpleNamespace(infer=author)),
                        patch.object(bench, "cases", return_value=self.rows)):
            context.start()
            self.addCleanup(context.stop)

    def measure(self, replay=False):
        with redirect_stdout(io.StringIO()):
            return bench.run(self.path, "grounded", "followup", replay=replay)

    def test_roundtrip(self):
        replies = ["next", "next", self.edit, [], ValueError(), "ask"]
        with patch.object(bench.local_model, "complete", side_effect=replies) as model:
            rows = self.measure()
        self.assertEqual([len(r["calls"]) for r in rows], [3, 1, 1, 1])
        self.assertEqual([r["outcome"] for r in rows], ["edit", "decline", "error", "clarify"])
        self.assertEqual([r["passed"] for r in rows], [True, True, False, True])
        self.assertEqual(model.call_args.args[2], dict(request=self.rows[-1][-1], layout=self.layout))
        with patch.object(bench.local_model.http.client, "HTTPConnection", side_effect=AssertionError):
            self.assertEqual(self.measure(replay=True), rows)
            with self.assertRaises(FileExistsError):
                self.measure()

    def test_trace_tampering(self):
        with patch.object(bench.local_model, "complete", side_effect=[self.edit, [], self.edit, "ask"]):
            rows = self.measure()
        for change in (dict(calls=[]), dict(calls=None), dict(calls=[{"response": []}]),
                       dict(calls=[{"response": self.edit}] * 2), dict(calls=[{"invalid": 1}]),
                       dict(request="New prompt"), dict(layout=[]), dict(passed=1),
                       dict(error="ValueError", outcome="error", reply=None, passed=False)):
            trial = [dict(rows[0], **change), *rows[1:]]
            self.path.write_text("".join(json.dumps(r) + "\n" for r in trial))
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.measure(replay=True)

    def test_service_failure_aborts(self):
        with patch.object(bench.local_model, "complete", side_effect=bench.local_model.InferenceUnavailable):
            with self.assertRaises(bench.local_model.InferenceUnavailable):
                self.measure()
        self.assertEqual(self.path.read_text(), "")

    def test_declining_every_negative_does_not_count_as_clarification(self):
        with patch.object(bench.local_model, "complete", side_effect=[self.edit, "ask", self.edit, []]):
            rows = self.measure()
        self.assertEqual(bench.plan_report.score(rows, True)[:4], ["4/4", "2/2", "2/2", "2/2"])
        self.assertEqual(bench.clarification(rows), ["0/1", 1, 1, "2/4", "0/2"])
        rows[1]["outcome"], rows[3]["outcome"] = "decline", "clarify"
        self.assertEqual(bench.clarification(rows), ["1/1", 0, 0, "4/4", "2/2"])

    def test_independent_pair_balance(self):
        synthetic = []
        for lang in ("en", "es-AR"):
            for n in range(10):
                case = ("ambig" if n < 3 else "clear") + str(n)
                for suffix, task in (("", "first"), ("-mixed", "decline")):
                    name = case + suffix
                    synthetic.append((lang, name, self.layout, task, "-", lang + name))
        with patch.object(bench, "cases", lambda suite: synthetic if suite == "independent" else []):
            self.assertEqual(bench.trials("independent"), synthetic)
            synthetic[0], synthetic[1] = synthetic[1], synthetic[0]
            with self.assertRaises(ValueError):
                bench.trials("independent")


class ReportSources(unittest.TestCase):
    directory = Path("synthetic")

    def setUp(self):
        self.files = {(suite, author): self.directory / f"{suite}-{author}.jsonl"
                      for suite in bench.SUITES for author in bench.AUTHORS}
        self.controls = [path for (suite, author), path in self.files.items()
                         if suite != "independent" and author != "grounded"]

    def test_archived_or_complete_rerun(self):
        for supplied in ([], self.controls):
            with self.subTest(count=len(supplied)), \
                    patch.object(Path, "exists", lambda path: path in supplied), \
                    patch.object(bench.plan_report, "read") as archived, \
                    patch.object(bench, "run") as replay, patch.object(bench, "summary") as summary:
                bench.report(self.directory)
                self.assertEqual(summary.call_count, 18)
                self.assertEqual(archived.call_count, 0 if supplied else 10)
                self.assertEqual(replay.call_count, 18 if supplied else 8)
                for (suite, author), path in self.files.items():
                    if not supplied and path in self.controls:
                        archived.assert_any_call(bench.plan_report.RESULTS, suite, author, changes=[])
                    else:
                        replay.assert_any_call(path, author, suite, replay=True, changes=None)

    def test_partial_controls_fail_before_replay(self):
        for n in range(1, len(self.controls)):
            with self.subTest(count=n), \
                    patch.object(Path, "exists", lambda path: path in self.controls[:n]), \
                    patch.object(bench.plan_report, "read") as archived, patch.object(bench, "run") as replay:
                with self.assertRaisesRegex(ValueError, "all earlier"):
                    bench.report(self.directory)
                archived.assert_not_called()
                replay.assert_not_called()


class FrozenComparison(unittest.TestCase):
    def test_published_results_and_host_differences(self):
        files = sorted(bench.ARCHIVE.glob("*.jsonl"))
        data = b"".join(path.read_bytes() for path in files)
        self.assertEqual(len(files), 8)
        self.assertEqual(len(data.splitlines()), 236)
        self.assertEqual(hashlib.sha256(data).hexdigest(), bench.ARCHIVE_SHA256)
        with patch.object(bench.local_model.http.client, "HTTPConnection", side_effect=AssertionError), \
                redirect_stdout(io.StringIO()) as output:
            bench.report(bench.ARCHIVE)
        rows = [line.split("\t") for line in output.getvalue().splitlines()]
        self.assertEqual([r[3] for r in rows if r[1:3] == ["grounded", "all"]],
                         ["36/36", "8/8", "12/16", "20/24", "23/32", "24/40"])
        self.assertEqual([r[3:8] + r[-2:] for r in rows if r[0] == "independent" and r[2] == "all"], [
            ["24/40", "11/20", "13/20", "6/20", "7", "20/40", "2/20"],
            ["22/40", "3/20", "19/20", "3/20", "0", "19/40", "2/20"],
            ["24/40", "4/20", "20/20", "4/20", "0", "23/40", "4/20"]])
        header = next(i for i, row in enumerate(rows) if row[3] == "unused final effect")
        differences = rows[header + 1:]
        self.assertEqual(len(differences), 5)
        self.assertEqual([r for r in differences if r[4] != r[5] or r[6] != r[7]],
                         [["transfer", "en", "walk", "another_change", "decline", "edit", "False", "True"]])

    def test_only_the_pinned_report_permits_unused_effects(self):
        directory = bench.ARCHIVE
        with patch.object(bench, "ARCHIVE_SHA256", "0" * 64), self.assertRaisesRegex(ValueError, "Changed"):
            bench.report(directory)
        with self.assertRaises(bench.UnusedCalls):
            bench.run(directory / "transfer-grounded.jsonl", "grounded", "transfer", replay=True)
        with patch.object(bench, "ARCHIVE", Path("other")), redirect_stdout(io.StringIO()), \
                self.assertRaises(bench.UnusedCalls):
            bench.report(directory)


class IndependentFixture(unittest.TestCase):
    def test_pinned_requests(self):
        data = Path(__file__).with_name("independent.tsv").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "8b1cd83cc237a891fa67b34946d024a9b6465147f6bd6b8339506187f8d0de50")
        independent = bench.trials("independent")
        self.assertEqual(len(independent), 40)
        for lang, name, layout, task, expected, prompt in independent:
            self.assertEqual(bench.plans.matches(layout, task, expected, []), task == "decline")
            self.assertLessEqual(len(prompt), 240)

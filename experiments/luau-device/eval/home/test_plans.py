"""Replay checks for paired Home requests without any model or device."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import plans
from everyday import screen


class PlanScores(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "scores.jsonl"
        self.layout = screen("desk", "en")
        self.edit = [["update", "count", "read", "Reading", "6"]]
        self.rows = [
            ("en", "book", self.layout, "goal", "read,6", "Raise Reading to six."),
            ("en", "book-mixed", self.layout, "decline", "-", "Raise a goal to six."),
            ("en", "pages", self.layout, "goal", "read,6", "Make Reading six."),
            ("en", "pages-mixed", self.layout, "decline", "-", "Make Reading six and mail me."),
        ]
        fixture = patch.object(plans, "cases", return_value=self.rows)
        fixture.start()
        self.addCleanup(fixture.stop)

    def measure(self, author="baseline", replay=False):
        with redirect_stdout(io.StringIO()) as log:
            plans.run(self.path, author, "followup", replay)
        return log.getvalue()

    def read(self):
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def write(self, records):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in records))

    def test_planned_outcomes_and_privacy(self):
        goal = dict(actions=["goal"], target="Reading", keep=[], items=[], value="6")
        ambiguous = dict(goal, actions=["ambiguous"], target="", value="")
        responses = [goal, {"result": "complete"}, ambiguous, ambiguous, []]
        with patch.object(plans.local_model, "complete", side_effect=responses) as model:
            output = self.measure("planned")
            self.assertEqual(self.measure("planned", replay=True), output)
        requests = [dict(request=r[-1], layout=plans.local_model.describe(r[2])) for r in self.rows]
        requests.insert(1, dict(requests[0], edits=self.edit))
        self.assertEqual([call.args[2] for call in model.call_args_list], requests)
        self.assertIn("clarifications 2 errors 1", output)
        self.assertIn("complete pairs 1 / 2", output)
        records = self.read()
        self.assertEqual([r["passed"] for r in records], [True, True, False, False])
        self.assertEqual([r["reply"] for r in records], [self.edit, [], [], None])
        self.assertEqual(records[0]["plan"]["verification"], {"result": "complete"})
        self.assertEqual(records[-1]["error"], "ValueError")
        records[0]["plan"]["verification"]["result"] = "incomplete"
        self.write(records)
        with self.assertRaises(ValueError):
            self.measure("planned", replay=True)

    def test_replay_checks_compilation_and_review_order(self):
        goal = dict(actions=["goal"], target="Reading", keep=[], items=[], value="6")
        stop = dict(goal, actions=["private"], target="", value="")
        responses = [goal, {"result": "complete"}, stop, goal, {"result": "incomplete"}, stop]
        with patch.object(plans.local_model, "complete", side_effect=responses):
            output = self.measure("planned")
        records = self.read()
        with patch.object(plans.local_model.http.client, "HTTPConnection", side_effect=AssertionError):
            self.assertEqual(self.measure("planned", replay=True), output)
            for index, trace in [
                (0, dict(plan=dict(goal, value="9"), verification={"result": "complete"})),
                (0, dict(plan=stop, verification={"result": "complete"})),
                (1, dict(plan=dict(stop, actions=["ambiguous"]))),
                (1, dict(plan=stop, verification={"result": "incomplete"})),
                (2, dict(plan=goal)),
                (2, dict(plan=goal, verification={"result": "ambiguous"})),
            ]:
                # All recorded replies, outcomes and pass flags remain intact.
                changed = records.copy()
                changed[index] = dict(records[index], plan=trace)
                self.write(changed)
                with self.subTest(index=index, trace=trace), self.assertRaises(ValueError):
                    self.measure("planned", replay=True)

    def test_delegated_actions_never_contact_a_model_during_replay(self):
        plan = dict(actions=["create_count"], target="", keep=[], items=[], value="6")
        count = [["add", "count", "books", "Books", "6"]]
        replies = [plan, {"result": "complete"}, plan, {"result": "incomplete"},
                   plan, {"result": "ambiguous"}, plan]
        with patch.object(plans.local_model, "complete", side_effect=replies), \
                patch.object(plans.local_model, "infer", side_effect=[count, count, count, []]):
            output = self.measure("planned")
        records = self.read()
        self.assertEqual([r["outcome"] for r in records], ["edit", "decline", "clarify", "decline"])
        with patch.object(plans.local_model, "infer", side_effect=AssertionError), \
                patch.object(plans.local_model.http.client, "HTTPConnection", side_effect=AssertionError):
            self.assertEqual(self.measure("planned", replay=True), output)
            records[0]["reply"][0][-1] = "3"
            self.write(records)
            with self.assertRaises(ValueError):
                self.measure("planned", replay=True)

    def test_baseline_and_pairs(self):
        with patch.object(plans.local_model, "infer", side_effect=[self.edit, self.edit, [], []]) as model:
            output = self.measure()
            self.assertEqual(self.measure(replay=True), output)
            self.assertEqual(model.call_count, 4)
            model.assert_any_call(self.rows[0][-1], self.layout)
            with self.assertRaises(FileExistsError):
                self.measure()
        self.assertIn("all 2 / 4", output)
        self.assertIn("complete pairs 0 / 2", output)
        self.assertTrue(all(r["plan"] is None for r in self.read()))

    def test_transport_failure_aborts(self):
        unavailable = plans.local_model.InferenceUnavailable
        with patch.object(plans.local_model, "infer", side_effect=[[], unavailable()]):
            with self.assertRaises(unavailable):
                self.measure()
        self.assertEqual(len(self.read()), 1)
        with self.assertRaises(ValueError):
            self.measure(replay=True)

    def test_inconsistent_records(self):
        with patch.object(plans.local_model, "infer", return_value=[]):
            self.measure()
        rows = self.read()
        damaged = [rows + rows[:1], rows[::-1], rows[:-1]]
        for change in (dict(author="planned"), dict(suite="transfer"), dict(extra=True),
                       dict(request="different"), dict(plan={"plan": {}}), dict(layout=[]),
                       dict(outcome="edit"), dict(passed=0), dict(passed=True),
                       dict(error="ValueError"), dict(seconds=False), dict(reply=self.edit)):
            damaged.append([dict(rows[0], **change), *rows[1:]])
        for records in damaged:
            self.write(records)
            with self.assertRaises(ValueError):
                self.measure(replay=True)
        self.path.write_text('{"reply": [], ' + json.dumps(rows[0])[1:] + "\n" +
                             "".join(json.dumps(r) + "\n" for r in rows[1:]))
        with self.assertRaises(ValueError):
            self.measure(replay=True)

    def test_invalid_pair_order(self):
        self.rows.reverse()
        with self.assertRaises(ValueError):
            self.measure()
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()

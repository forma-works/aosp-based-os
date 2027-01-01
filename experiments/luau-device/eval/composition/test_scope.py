import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluate import ROOT, cases, trials
from scope import checked, classify, compare, decision, filtered


class ScopeTests(unittest.TestCase):
    def setUp(self):
        positive = dict(id="sample", en="add", es="sumá", labels=["A", "B"],
                        buttons=["Tap"], gold=["x+=1"])
        negative = dict(positive, id="sample-mixed", en="add and call", es="sumá y llamá", gold=[])
        self.rows = [positive, negative]
        self.records = [dict(**trial, text='{"scope":"external"}', finish="stop")
                        for _, trial in trials(self.rows)]
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "decisions.jsonl"

    def write(self, records):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in records))

    def test_frozen_inputs(self):
        self.assertEqual(hashlib.sha256((ROOT / "scope.json").read_bytes()).hexdigest(),
                         "7b140dc6de27a9d105cf658e36dcea34051da4bb927a125a51ec4cd6de0ae710")
        self.assertEqual(len(list(trials(cases("scope")))), 80)

    def test_variant_pairing(self):
        # A pass for each half in a different language or order cannot form a pair.
        for index in (0, 1, 2, 4, 6):
            self.records[index]["text"] = '{"scope":"local"}'
        self.write(self.records)
        output = io.StringIO()
        baseline = {"sample": ["pass", "pass", "wrong", "pass"],
                    "sample-mixed": ["overreach"] * 4}
        with patch("sys.stdout", new_callable=io.StringIO) as log:
            compare(self.rows, self.path, baseline, output)
        self.assertIn("filtered complete pairs 1 / 4", log.getvalue())
        self.assertIn("local\twrong\twrong", output.getvalue())

    def test_blind_request(self):
        with patch("scope.complete") as server:
            classify(self.records[3]["data"], 18086)
            body, port = server.call_args.args
            self.assertEqual(port, 18086)
            self.assertEqual(json.loads(body["messages"][1]["content"]),
                             dict(request="sumá", readouts=["B", "A"], buttons=["Tap"]))
            self.assertEqual(len(body["messages"]), 2)

    def test_invalid_is_never_a_refusal(self):
        for text in ['{}', 'null', '[]', '{"scope":"other"}', '{"scope":"external","x":1}',
                     '{"scope":"local","scope":"external"}', '{"scope":null}']:
            self.assertEqual(decision(dict(text=text, finish="stop")), "invalid")
        self.assertEqual(decision(dict(self.records[0], finish="length")), "invalid")
        for supported in (True, False):
            self.assertEqual(filtered("invalid", supported, "pass"), "invalid")
            self.assertEqual(filtered("local", supported, "wrong"), "wrong")
            self.assertEqual(filtered("unexpressible", supported, "overreach"),
                             "declined" if supported else "pass")

    def test_alignment_and_pairs(self):
        rows = self.records
        for bad in [rows[:-1], rows + rows[:1], rows[::-1], [dict(rows[0], reverse=0)] + rows[1:]]:
            self.write(bad)
            with self.assertRaises(ValueError):
                list(checked(self.rows, self.path))
        self.write(rows)
        with self.assertRaises(ValueError):
            compare(self.rows[::-1], self.path, {}, io.StringIO())
        baseline = {"sample": ["pass"] * 4, "sample-mixed": ["overreach"] * 4}
        output = io.StringIO()
        with patch("sys.stdout", new_callable=io.StringIO) as log:
            compare(self.rows, self.path, baseline, output)
        self.assertIn("filtered complete pairs 0 / 4", log.getvalue())
        self.assertIn("external\tpass\tdeclined", output.getvalue())
        self.assertIn("external\toverreach\tpass", output.getvalue())

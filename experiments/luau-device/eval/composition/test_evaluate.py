import json
from pathlib import Path
import tempfile
import unittest

from evaluate import cases, evaluate, packet, score, trials


def reply(raw):
    return dict(text=json.dumps(dict(rules=raw)), finish="stop")


class EvaluationTest(unittest.TestCase):
    def test_blind_packet_and_order(self):
        row = dict(id="test", labels=["A", "B", "C"], buttons=["Move", "Clear"],
                   en="test", es="prueba", gold=["x>1:x-=2,y+=2", "z=0"])
        self.assertEqual(packet(row, "es", True), dict(
            request="prueba", buttons=["Clear", "Move"], readouts={"x":"C","y":"B","z":"A"}))
        self.assertEqual(score(row, True, reply(["x=0", "z>1:z-=2,y+=2"]))[0], "pass")
        status, diff = score(row, True, reply(row["gold"]))
        self.assertEqual(status, "wrong")
        self.assertIn("before", diff)
        self.assertEqual(score(row, False, reply([]))[0], "declined")

    def test_no_credit_for_broken_declines(self):
        row = cases("controls")[-1]
        self.assertEqual(score(row, False, reply(["x=5"]))[0], "overreach")
        for bad in [reply(["x=100"]), dict(text='{"rules":[],"rules":[]}', finish="stop"),
                    dict(text='{"rules":[]}', finish="length"), reply(None)]:
            self.assertEqual(score(row, False, bad)[0], "invalid")

    def test_coverage(self):
        rows = cases("controls")[:1]
        records = [dict(**trial, **reply(["x+=3"])) for _, trial in trials(rows)]
        self.assertEqual(len(records), 2)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "trial"
            for bad in [records[:1], records * 2, records[::-1]]:
                path.write_text("".join(json.dumps(r) + "\n" for r in bad))
                with self.assertRaises(ValueError):
                    evaluate(rows, path)

"""Independent controls for the everyday benchmark and saved replies."""
import hashlib
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from everyday import cases, matches, run, screen


class EverydayTest(unittest.TestCase):
    def test_matrix(self):
        for name, size, edits in [("everyday", 36, 20), ("paraphrases", 8, 6), ("transfer", 16, 10),
                                  ("followup", 24, 12), ("unseen", 32, 16)]:
            rows = list(cases(name))
            self.assertEqual(len(rows), size)
            self.assertEqual(len({r[-1] for r in rows}), size)
            self.assertEqual(sum(r[0] == "en" for r in rows), size // 2)
            self.assertEqual(sum(r[3] != "decline" for r in rows), edits)
            for _, _, base, task, expected, _ in rows:
                self.assertEqual(matches(base, task, expected, []), task == "decline")
                self.assertFalse(matches(base, task, expected, [["theme", "plum"]]))

    def test_frozen_followup_pairs(self):
        path = Path(__file__).with_name("followup.tsv")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "3b64a5a4a3a6a239e3a3c93ec1d28a8c75abef0969cb62c792c7e3f07ba7457a")
        rows = list(cases("followup"))
        for positive, negative in zip(rows[::2], rows[1::2]):
            lang, case, layout, task, _, prompt = positive
            self.assertIn(task, ("zone", "goal", "list"))
            self.assertEqual(negative[:4], (lang, case + "-mixed", layout, "decline"))
            self.assertNotEqual(negative[-1], prompt)

    def test_unseen_fixture(self):
        path = Path(__file__).with_name("unseen.tsv")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "c585d449ee7146ceca4ea867cf4a43a38f4c2e852c0565176bcc8c711a7a8bd1")
        prompts = {row[-1] for suite in ("everyday", "paraphrases", "transfer", "followup")
                   for row in cases(suite)}
        rows = list(cases("unseen"))
        self.assertTrue(prompts.isdisjoint(row[-1] for row in rows))
        for positive, negative in zip(rows[::2], rows[1::2]):
            lang, case, layout, task, _, _ = positive
            self.assertNotEqual(task, "decline")
            self.assertEqual(negative[:4], (lang, case + "-mixed", layout, "decline"))

    def test_all_items_in_order(self):
        base = screen("bag", "en")
        one = ["add", "check", "tea", "Tea", "-"]
        two = ["add", "check", "jam", "Jam", "-"]
        self.assertTrue(matches(base, "list", "Tea,Jam", [one, two]))
        for reply in [[one], [two, one], [one, two, two],
                      [one, ["add", "check", "tea", "Jam", "-"]],
                      [one, ["add", "check", "lights", "Jam", "-"]]]:
            self.assertFalse(matches(base, "list", "Tea,Jam", reply))

    def test_zone_preserves_card(self):
        base = screen("time", "en")
        for key, name, ok in [("shift", "Shift", True), ("tokyo", "Shift", False),
                              ("shift", "London", False)]:
            reply = [["update", "clock", key, name, "Europe/Paris"]]
            self.assertEqual(matches(base, "zone", "shift,Europe/Paris", reply), ok)

    def test_recorded_suites(self):
        results = Path(__file__).resolve().parents[1] / "results"
        for revision, suites in [
            ("b13560f", ("everyday", "paraphrases", "transfer")),
            ("67fb90f", ("followup",)),
            ("58839c6", ("everyday", "paraphrases", "transfer", "followup")),
        ]:
            for suite in suites:
                with self.subTest(revision=revision, suite=suite), redirect_stdout(io.StringIO()):
                    run(results / f"{suite}-{revision}.jsonl", True, suite)

    def test_replay_integrity(self):
        rows = [dict(language=l, case=k, layout=b, task=t, expected=e, request=p,
                     reply=[], error=None, passed=t == "decline")
                for l, k, b, t, e, p in cases("paraphrases")]
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            out = Path(tmp) / "run.jsonl"
            def write(data):
                out.write_text("".join(json.dumps(r) + "\n" for r in data))
            write(rows)
            run(out, True, "paraphrases")
            for bad in [rows[:-1], rows + rows[:1], rows[::-1], [dict(rows[0], passed=True), *rows[1:]]]:
                write(bad)
                with self.assertRaises(ValueError):
                    run(out, True, "paraphrases")


if __name__ == "__main__":
    unittest.main()

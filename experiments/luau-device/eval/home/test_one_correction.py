"""Regression cases for scoring an outcome rather than a plausible edit."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import one_correction as bench


class OutcomeTest(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="case", lang="en", group="clear", task="goal",
                        first="Raise the Cups goal to six", second="Set Cups to 6",
                        base=[["count", "cups", "Cups", "4"], ["check", "book", "Book", "-"]],
                        edit=[["update", "count", "cups", "Cups", "6"]])
        self.base = bench.base(self.row)
        self.correct = dict(action="edit", id="cups", label="Cups", value="6")
        self.wrong = dict(action="title", value="Six")

    def test_cases(self):
        rows = bench.cases()
        self.assertEqual(len(set(row["id"] for row in rows)), 132)
        self.assertEqual(len({row[key] for row in rows for key in ("first", "second")}), 264)
        for lang in ("en", "es-AR"):
            self.assertEqual(Counter(row["group"] for row in rows if row["lang"] == lang),
                             dict(clear=24, literal=6, ambiguous=6, combined=6, outside=12, mixed=12))
        for row in rows:
            if row["edit"]:
                self.assertFalse(bench.matches(row, bench.base(row)))

    def test_requires_both_sides_of_each_surface_pair(self):
        rows = bench.cases("surfaces")
        self.assertEqual(len({r[k] for r in rows for k in ("first", "second")}), 48)
        self.assertEqual(Counter(r["lang"] for r in rows[::2]), {"en": 6, "es-AR": 6})
        decline = dict(screen=None, outcome="decline", reply=[])
        results = []
        for home, away in zip(rows[::2], rows[1::2]):
            success = dict(screen=bench.apply(bench.base(home), home["edit"]),
                           outcome="edit", reply=home["edit"])
            results += [(home, [success]), (away, [decline, decline])]
        self.assertEqual(bench.paired(results), dict(pairs=12, strict=12, home=12, wrong_screen=0))
        results[1][1][1] = results[0][1][0]
        results[3][1][0] = dict(decline, outcome="clarify")
        results[5][1][1] = dict(decline, outcome="error", reply=None)
        self.assertEqual(bench.paired(results), dict(pairs=12, strict=9, home=12, wrong_screen=1))
        with self.assertRaises(ValueError):
            bench.paired(results[:-1])
        with self.assertRaises(ValueError):
            bench.paired(results[::-1])

    def test_whole_screen(self):
        self.row["edit"].append(["add", "note", "*", "Leave at 8", "-"])
        screen = bench.apply(self.base, self.row["edit"])
        screen[-1][1] = "later"
        self.assertTrue(bench.matches(self.row, screen))
        for i, j, value in ((0, 1, "mint"), (0, 2, "Morning"), (1, 1, "newcups"),
                            (1, 3, "7"), (2, 2, "Books"), (3, 0, "check"), (3, 2, "Leave")):
            edited = deepcopy(screen)
            edited[i][j] = value
            self.assertFalse(bench.matches(self.row, edited))
        self.assertFalse(bench.matches(self.row, screen[:-1]))
        self.assertFalse(bench.matches(self.row, screen[:1] + screen[1:][::-1]))

    def run_turns(self, *answers):
        def simulate(probe, base, reply):
            self.assertEqual(base, self.base)
            return bench.apply(base, reply)

        with patch.object(bench.local_model, "complete", side_effect=answers) as calls, \
                patch.object(bench, "preview", side_effect=simulate):
            record = bench.trial(self.row, "local", Path("test"))
        self.assertEqual([c.args[2] for c in calls.call_args_list], [
            dict(layout=bench.local_model.describe(self.base), request=self.row[key])
            for key in ("first", "second")[:len(answers)]])
        with patch.object(bench.local_model, "complete", side_effect=AssertionError):
            self.assertEqual(record, bench.trial(self.row, "local", None, record))
        return record, bench.score(self.row, record["turns"])

    def test_stop_after_first_and_retry_only_once(self):
        _, score = self.run_turns(self.correct)
        self.assertEqual((score["first"], score["complete"], score["turns"]), (1, 1, 1))
        _, score = self.run_turns(self.wrong, self.correct)
        self.assertEqual((score["first"], score["complete"], score["recovered_after_wrong"]), (0, 1, 1))
        _, score = self.run_turns(self.wrong, self.wrong)
        self.assertEqual((score["complete"], score["wrong_last"]), (0, 1))

        self.assertEqual(score["wrong_any"], 1)

    def test_lucky_guess_never_stops_a_clarification(self):
        self.row["group"] = "ambiguous"
        _, score = self.run_turns(self.correct, self.correct)
        self.assertEqual((score["first"], score["recovered"], score["guesses"]), (0, 1, 1))

    def test_refusal_error_and_exposure(self):
        for group in bench.OUTSIDE:
            self.row.update(group=group, edit=[])
            decline = dict(action="decline")
            _, score = self.run_turns(decline, decline)
            self.assertEqual((score["declined_both"], score["complete"], score["exposed"]), (1, 0, 0))
            _, score = self.run_turns(ValueError(), self.correct)
            self.assertEqual((score["errors"], score["declined_both"], score["exposed"]), (1, 0, 1))
            _, score = self.run_turns(self.wrong, self.correct)
            self.assertEqual((score["exposed"], score["complete"]), (1, 0))

    def test_no_inference_on_bad_or_incomplete_replay(self):
        record, _ = self.run_turns(self.correct)
        with tempfile.TemporaryDirectory() as work, patch.object(bench, "cases", return_value=[self.row]), \
                patch.object(bench.local_model, "complete", side_effect=AssertionError):
            path = Path(work) / "trace"
            for bad in ([], [None], [record, record], [dict(record, id="other")],
                        [dict(record, turns=record["turns"] * 2)],
                        [dict(record, turns=[])],
                        [dict(record, turns=[dict(record["turns"][0], seconds=-1)])],
                        [dict(record, turns=[dict(record["turns"][0], calls=None)])],
                        [dict(record, turns=[dict(record["turns"][0], screen=self.base)])]):
                path.write_text("".join(json.dumps(r) + "\n" for r in bad))
                with self.assertRaises(ValueError):
                    bench.run("local", path, None, replay=True)

    def test_outage_is_fatal(self):
        with patch.object(bench.local_model, "complete", side_effect=bench.local_model.InferenceUnavailable):
            with self.assertRaises(bench.local_model.InferenceUnavailable):
                bench.trial(self.row, "local", Path("test"))

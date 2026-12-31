import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from compare_home import compare, load, pair_scores, replay_review

RESULTS = Path(__file__).parent / "results"


class Comparisons(unittest.TestCase):
    def setUp(self):
        self.baseline = RESULTS / "home-0980df6.jsonl"
        self.full = RESULTS / "home-dcf7ce7.jsonl"

    def test_partial_run_needs_explicit_comparison(self):
        with self.assertRaises(ValueError):
            load(self.baseline)
        output = io.StringIO()
        with redirect_stdout(output):
            changes = compare(load(self.baseline, allow_prefix=True), load(self.full))
        self.assertIn("4 -> 25 of 44", output.getvalue())
        self.assertEqual([i for i, change, row in changes if change == "loss"], [13, 21])
        self.assertEqual(sum(change == "gain" for i, change, row in changes), 23)

    def test_review_only_suppresses_edits_and_preserves_errors(self):
        rows = load(RESULTS / "home-72b4aa7.jsonl")
        reviewed = list(replay_review(rows))
        self.assertEqual(len(reviewed), len(rows))
        self.assertTrue(any(row["error"] for row in rows))
        self.assertTrue(any(not a["passed"] and b["passed"] for a, b in zip(rows, reviewed)))
        for old, new in zip(rows, reviewed):
            with self.subTest(request=old["request"]):
                if old["error"] or old["passed"]:
                    self.assertEqual(new, old)
                if old != new:
                    self.assertEqual(new["reply"], [])
                    self.assertTrue(new["passed"])

    def test_identical_replies_have_no_changes(self):
        rows = load(self.full)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(compare(rows, rows), [])

    def test_paired_suite_requires_matching_prompts(self):
        from home.evaluate import cases, passes
        records = [dict(intent=k, language=lang, request=p, error=None,
                        reply=[], passed=passes(k, lang, []))
                   for k, lang, p in cases(paired=True)]
        self.assertEqual(list(pair_scores(records)), [False] * 12)
        # English edits pass, Spanish edits fail. Do not mix languages or
        # count the unfinished Spanish pair at the end of the prefix.
        changed = [dict(row, passed=row["passed"] or row["language"] == "en") for row in records]
        self.assertEqual(list(pair_scores(changed)), [True, False] * 6)
        output = io.StringIO()
        with redirect_stdout(output):
            compare(records[:7], changed, paired=True)
        self.assertIn("Both correct: 0 -> 2 of 3 pairs", output.getvalue())
        with tempfile.TemporaryDirectory() as tmp:
            trial = Path(tmp) / "pairs.jsonl"
            trial.write_text("".join(json.dumps(row) + "\n" for row in records))
            self.assertEqual(load(trial, paired=True), records)
            with self.assertRaises(ValueError):
                load(trial, allow_prefix=True)
            with self.assertRaises(ValueError):
                load(self.full, paired=True)

    def test_changed_question_score_or_length(self):
        rows = load(self.full)
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "comparison.jsonl"
            for altered in [[], rows + rows[:1], rows[1:], [rows[1], rows[0], *rows[2:]],
                            [dict(rows[0], passed=not rows[0]["passed"]), *rows[1:]]]:
                candidate.write_text("".join(json.dumps(row) + "\n" for row in altered), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load(candidate, allow_prefix=True)


if __name__ == "__main__":
    unittest.main()

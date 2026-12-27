import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from compare_home import compare, load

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

    def test_identical_replies_have_no_changes(self):
        rows = load(self.full)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(compare(rows, rows), [])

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

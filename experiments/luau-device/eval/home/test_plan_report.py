"""Controls for the published Home comparison."""
import hashlib
import unittest

from plan_report import AUTHORS, PAIRED, RESULTS, SUITES, read, score


class Comparison(unittest.TestCase):
    def test_no_edit_and_complete_pairs(self):
        def row(task, outcome, ok, seconds):
            return dict(task=task, outcome=outcome, passed=ok, seconds=seconds)

        rows = [row("goal", "edit", True, 2), row("decline", "clarify", True, 3),
                row("zone", "edit", True, 9), row("decline", "edit", False, 4),
                row("list", "clarify", False, 1), row("decline", "decline", True, 6),
                row("note", "edit", True, 6), row("decline", "error", False, 8)]
        self.assertEqual(score(rows, True), ["5/8", "3/4", "2/4", "1/4", 1, 2, 1, "5.00"])
        self.assertEqual(score(rows, False)[3], "-")

    def test_published_comparison(self):
        captures = sorted(RESULTS.glob("*.jsonl"))
        self.assertEqual(len(captures), 10)
        digest = hashlib.sha256(b"".join(p.read_bytes() for p in captures))
        self.assertEqual(digest.hexdigest(),
                         "06cca74907318e5e77442ad1a4ee896d908ee25c912c9e2bb8ee0f2fa5bf9558")
        changes, scores = [], {}
        for suite in SUITES:
            scores[suite] = [score(read(RESULTS, suite, author, changes), suite in PAIRED)
                             for author in AUTHORS]
        self.assertEqual([row[:7] for row in scores["unseen"]], [
            ["20/32", "8/16", "12/16", "4/16", 4, 0, 0],
            ["21/32", "6/16", "15/16", "5/16", 1, 3, 0]])
        self.assertEqual([[row[0] for row in scores[name]] for name in SUITES[:-1]],
                         [["36/36", "23/36"], ["8/8", "8/8"], ["16/16", "11/16"], ["12/24", "18/24"]])
        self.assertEqual(changes, [
            ("everyday", "en", "which", "decline", "clarify"),
            ("everyday", "es-AR", "which", "decline", "clarify"),
            ("followup", "es-AR", "lima-mixed", "decline", "clarify"),
            ("followup", "en", "brisbane-mixed", "decline", "clarify")])

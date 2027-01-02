"""Regression checks for the one-correction measurement."""
import json
import unittest

from trials import DECK, measure, score


class Trials(unittest.TestCase):
    def test_scope_recording_tracks_only_the_reviewed_fixes(self):
        source = DECK.parent / "results" / "scope-checks.jsonl"
        runs = [json.loads(row) for row in source.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(runs), 20)
        changed = [run for run in runs if run["before"] != run["after"]]
        self.assertEqual(len(changed), 3)
        for run in changed:
            self.assertIn(run["before"]["kind"], ("home", "settings"))
            self.assertIn(run["after"]["kind"], ("answer", "unsupported"))
            self.assertFalse(run["after"]["target"])

    def test_recorded_scores_can_be_reproduced_offline(self):
        for revision, name, totals in [
                ("00d4e46", "development", (6, 8, 0)),
                ("0f1a1cd", "development", (14, 15, 0)),
                ("0f1a1cd", "challenges", (12, 14, 0)),
                ("9ef9ca5", "challenges", (14, 15, 0))]:
            with self.subTest(revision=revision, cases=name):
                deck = DECK if name == "development" else DECK.with_name("challenges.jsonl")
                source = DECK.parent / "results" / f"{revision}-{name}.jsonl"
                cases = [json.loads(row) for row in deck.read_text(encoding="utf-8").splitlines()]
                runs = [json.loads(row) for row in source.read_text(encoding="utf-8").splitlines()]
                self.assertEqual([run["case"] for run in runs], cases)
                self.assertTrue(all(len(run["replies"]) == 2 for run in runs))
                self.assertEqual(tuple(map(sum, zip(*(score(run) for run in runs)))), totals)

    def test_prompts_never_include_reference_answers(self):
        requests = []
        def ask(request):
            requests.append(request)
            return {"kind": "answer", "target": "", "text": "Hi"}
        cases = [json.loads(line) for line in DECK.read_text().splitlines()]
        self.assertEqual(len(cases), 16)
        for case in cases:
            measure(case, ask)
            first, second = requests[-2:]
            self.assertEqual(set(first), {"prompt", "app", "apps", "shared", "history"})
            self.assertEqual(set(second), set(first))
            self.assertFalse(first["history"])
            self.assertEqual(second["history"], [{"user": case["first"], "answer": "Hi"}])
            self.assertEqual(second["prompt"], case["correction"])

    def test_wrong_destination_counts_even_if_corrected(self):
        record = {"case": {"expected": "open", "target": "Clock"},
                  "replies": [{"kind": "open", "target": "Calendar"},
                              {"kind": "open", "target": "Clock"}]}
        self.assertEqual(score(record), (False, True, True))
        record["replies"][0] = {"kind": "answer", "target": ""}
        self.assertEqual(score(record), (False, True, False))

    def test_trial_passes_proposal_type_without_the_answer_key(self):
        requests = []
        def ask(request):
            requests.append(request)
            return {"kind": "open", "target": "Calendar", "text": "Open Calendar?"}
        measure(dict(app="Files", shared="", first="Open Calendar", correction="Actually Clock",
                     expected="open", target="Clock"), ask)
        self.assertEqual(requests[1]["history"], [
            {"user": "Open Calendar", "answer": "Open Calendar?", "proposal": "open"}])

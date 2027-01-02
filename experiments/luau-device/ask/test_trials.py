"""Regression checks for the one-correction measurement."""
import json
import unittest

from trials import DECK, measure, score


class Trials(unittest.TestCase):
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

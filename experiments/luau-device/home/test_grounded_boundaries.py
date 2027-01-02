"""A schema-valid model reply can still misread the boundaries of a request."""
import unittest
from unittest.mock import patch

import grounded
import local_model


class GroundedBoundaries(unittest.TestCase):
    empty = [["v1", "blue", "My day"]]
    counters = empty + [["count", "read", "Reading", "5"], ["count", "walk", "Walks", "7"]]

    def propose(self, prompt, action, **fields):
        replies = [dict(action=action), dict(action=action, **fields), {"effect": "layout_only"}]
        base = self.counters if action == "goal" else self.empty
        with patch.object(local_model, "complete", side_effect=replies):
            return grounded.infer(prompt, base)

    def test_instruction_after_list_does_not_hide_omissions(self):
        prompt = "Tea, Jam, Milk, make a checklist."
        items = ["Tea", "Jam", "Milk"]
        for missing in range(len(items)):
            with self.subTest(missing=missing):
                supplied = items[:missing] + items[missing + 1:]
                self.assertEqual(self.propose(prompt, "checklist", items=supplied), [])
        self.assertEqual([row[3] for row in self.propose(prompt, "checklist", items=items)], items)

    def test_partial_amount_is_not_a_goal(self):
        for number, fragment in (("3.5", "3"), ("3,5", "3"), ("-3", "3"),
                                 ("twenty five", "twenty"), ("twenty-six", "six")):
            with self.subTest(number=number):
                self.assertEqual(self.propose("Set Reading to " + number, "goal",
                                              target="Reading", amount=fragment), [])
        self.assertEqual(self.propose("Set Reading to 3.", "goal", target="Reading", amount="3"),
                         [["update", "count", "read", "Reading", "3"]])

    def test_multiple_changes_cannot_collapse_to_one_goal(self):
        prompt = "Raise Reading to nine and Walks to ten"
        for target, amount in (("Reading", "nine"), ("Walks", "ten")):
            with self.subTest(target=target):
                self.assertEqual(self.propose(prompt, "goal", target=target, amount=amount), [])

    def test_amount_must_belong_to_target(self):
        prompt = "Keep Reading as it is and make nine the new goal for Walks"
        self.assertEqual(self.propose(prompt, "goal", target="Reading", amount="nine"), [])
        self.assertEqual(self.propose(prompt, "goal", target="Walks", amount="nine"),
                         [["update", "count", "walk", "Walks", "9"]])

    def test_note_must_not_truncate_or_swallow_a_command(self):
        prompt = "Add a note saying 'Call Jo'"
        for suffix, fragment in (("", "Call"), (" then call Jo", "Call"),
                                 (" and email Sam", "Call Jo' and email Sam")):
            with self.subTest(suffix=suffix):
                self.assertEqual(self.propose(prompt + suffix, "note", text=fragment), [])
        text = "Call Jo and email Sam"
        self.assertEqual(self.propose(f"Add a note saying “{text}”", "note", text=text),
                         [["add", "note", "calljoand", text, "-"]])

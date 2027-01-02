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

    def test_only_a_proven_preservation_clause_can_skip_review(self):
        for prompt in ("Set Walks to nine and leave Reading alone",
                       "No me toques Reading. Subí Walks a nueve",
                       "Set Walks to nine and log a walk",
                       "Set Walks to nine and leave Walks alone",
                       "Set Walks to nine and leave Reading alone. Email Pat."):
            amount = "nueve" if "nueve" in prompt else "nine"
            replies = [dict(action="goal"), dict(action="goal", target="Walks", amount=amount),
                       dict(effect="progress")]
            with self.subTest(prompt=prompt), patch.object(local_model, "complete", side_effect=replies) as call:
                result = grounded.infer(prompt, self.counters)
                if prompt.startswith("No me") or prompt.endswith("Reading alone"):
                    self.assertEqual(result, [["update", "count", "walk", "Walks", "9"]])
                    self.assertEqual(call.call_count, 2)
                else:
                    self.assertEqual(result, [])

    def test_changing_a_protected_card_or_both_counters_is_never_an_edit(self):
        for prompt in ("Set Walks to 9 without touching Reading", "Subí Walks a 9 sin tocar Reading",
                       "Set both Walks and Reading to 9", "Set Walks and Reading to 9",
                       "Do not set Reading to 9", "Don’t change Reading to 9", "No subas Reading a 9"):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.propose(prompt, "goal", target="Reading", amount="9"), [])
        mixed = self.counters + [["check", "train", "Train", "-"]]
        for prompt in ("Do not remove Train", "Remove Walks but leave Train alone", "No borres Train"):
            replies = [dict(action="remove"), dict(action="remove", target="Train"), dict(effect="layout_only")]
            with self.subTest(prompt=prompt), patch.object(local_model, "complete", side_effect=replies):
                self.assertEqual(grounded.infer(prompt, mixed), [])

    def test_relative_changes_are_not_absolute_goals(self):
        for prompt in ("Increase Reading by two", "Bajá la meta de Reading en dos",
                       "Give Reading two more", "Subí Reading dos más"):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.propose(prompt, "goal", target="Reading", amount="2"), [])
        self.assertEqual(self.propose("Bajá Reading a dos", "goal", target="Reading", amount="2"),
                         [["update", "count", "read", "Reading", "2"]])

    def test_list_items_cannot_mask_progress_changes(self):
        for prompt, items in (("Shopping list: Apples and mark them as bought", ["Apples", "mark them as bought"]),
                              ("Lista de compras: Pan y marcalo como comprado", ["Pan", "marcalo como comprado"])):
            with self.subTest(prompt=prompt), patch.object(local_model, "complete", return_value=dict(
                    action="checklist", items=items)):
                self.assertEqual(grounded.infer(prompt, self.empty), [])
